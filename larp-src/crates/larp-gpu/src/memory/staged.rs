//! A device-local address table and its matching descriptor run. Lists keep
//! the version they recorded. An occupied descriptor is changed only when
//! no list still owns that version; otherwise the heap needs another run.

use std::collections::{BTreeMap, BTreeSet};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use larp_shader::emit::MEMORY_PAGES;
use windows::Win32::Graphics::Direct3D12::{ID3D12DescriptorHeap, ID3D12Resource};

use crate::descriptor::host::HostHeap;
use crate::host::Host;
use crate::hostmem::Pool;
use crate::shadow::Shadow;

use super::COPIES;

const ENTRY_BYTES: usize = size_of::<[u32; 2]>();
static ACTIVE: AtomicBool = AtomicBool::new(false);

pub(crate) fn active() -> bool {
    ACTIVE.load(Ordering::Acquire)
}

#[derive(Default)]
struct State {
    pending: BTreeMap<u32, [u32; 2]>,
    occupied: BTreeSet<u32>,
    readers: [u64; 2],
    /// Raw UAV descriptors don't themselves keep the buffers alive.
    copies: Vec<(u32, Arc<Shadow>)>,
}

impl State {
    fn update(&mut self, page: u32, words: [u32; 2]) {
        self.pending.insert(page, words);
        if words[0] == 0 {
            self.occupied.remove(&page);
        } else {
            self.occupied.insert(page);
        }
    }

    /// Recycle a version only when the heap run owns it alone. Include pages
    /// cleared since the previous use, even if their old updates stayed queued.
    fn reseed(&mut self, pages: &BTreeSet<u32>, entries: &[u32]) {
        for &old in self.occupied.difference(pages) {
            self.pending.insert(old, [0, 0]);
        }
        for &page in pages {
            self.pending.insert(page, words(entries, page));
        }
        self.occupied.clone_from(pages);
        self.readers = [0; 2];
        self.copies.clear();
    }
}

fn words(entries: &[u32], page: u32) -> [u32; 2] {
    let at = page as usize * 2;
    [entries[at], entries[at + 1]]
}

pub(crate) struct StagedDirectory {
    pub(crate) buffer: ID3D12Resource,
    pub(super) gpu: u64,
    pub(super) base: u32,
    // The title can release its heap after a list records the binding.
    _heap: ID3D12DescriptorHeap,
    state: Mutex<State>,
}

impl StagedDirectory {
    pub(super) fn new(host: &Host, heap: &HostHeap) -> Option<Arc<Self>> {
        // A committed buffer made without CREATE_NOT_ZEROED starts with all
        // pages absent; initialization uploads only entries already present.
        let buffer = host.uav_buffer(Pool::Bind, u64::from(MEMORY_PAGES) * ENTRY_BYTES as u64)?;
        let base = heap.dynamic(COPIES + 1)?;
        heap.null_raw_uav_at(base);
        crate::host::name(&buffer, || "title memory by address: staged VRAM directory".into());
        // SAFETY: a live device-local buffer.
        let gpu = unsafe { buffer.GetGPUVirtualAddress() };
        if !ACTIVE.swap(true, Ordering::AcqRel) {
            tracing::info!("DelusionUMFIX: staged VRAM address table enabled");
        }
        Some(Arc::new(Self { buffer, gpu, base, _heap: heap.heap.clone(), state: Mutex::default() }))
    }

    pub(super) fn reseed(&self, pages: &BTreeSet<u32>, entries: &[u32]) {
        self.state.lock().unwrap_or_else(|e| e.into_inner()).reseed(pages, entries);
    }

    pub(super) fn changed(&self, pages: &mut BTreeSet<u32>, entries: &[u32]) {
        let mut state = self.state.lock().unwrap_or_else(|e| e.into_inner());
        for page in std::mem::take(pages) {
            state.update(page, words(entries, page));
        }
    }

    pub(super) fn hold_copies(&self, copies: impl Iterator<Item = (u32, Arc<Shadow>)>) {
        let mut state = self.state.lock().unwrap_or_else(|e| e.into_inner());
        state.copies.clear();
        state.copies.extend(copies);
    }

    /// Only called when the retired run owns this version alone. Its heap
    /// slots also keep resources, so clear them before releasing our pins.
    pub(super) fn release_views(&self, heap: &HostHeap) {
        let mut state = self.state.lock().unwrap_or_else(|e| e.into_inner());
        for (number, _) in state.copies.drain(..) {
            heap.null_raw_uav_at(self.base + 1 + number);
        }
    }

    /// Called under the host submission lock, before the consuming lists
    /// are sent. Later CPU discoveries stay pending for another submission.
    pub(crate) fn prepare(&self, host: &Host) -> Option<Upload> {
        let (pending, readers) = {
            let mut state = self.state.lock().unwrap_or_else(|e| e.into_inner());
            if state.pending.is_empty() {
                return None;
            }
            (std::mem::take(&mut state.pending), state.readers)
        };
        let bytes = pending.len() * ENTRY_BYTES;
        let Some((buffer, mapping)) = host.upload_buffer(Pool::Upload, bytes as u64) else {
            crate::host::fail(format_args!("DelusionUMFIX: could not allocate {bytes} bytes for address-table updates"));
        };
        let spans = pack(pending, |index, entry| {
            // SAFETY: the mapped upload buffer holds `bytes` and each
            // index in the packed plan writes one entry inside it.
            unsafe { mapping.add(index * ENTRY_BYTES).cast::<[u32; 2]>().write_unaligned(entry) };
        });
        Some(Upload { buffer, spans, bytes, readers })
    }

    pub(crate) fn read_by(&self, queue: usize, fence: u64) {
        self.state.lock().unwrap_or_else(|e| e.into_inner()).readers[queue] = fence;
    }
}

pub(crate) struct Upload {
    pub(crate) buffer: ID3D12Resource,
    pub(crate) spans: Vec<Span>,
    pub(crate) bytes: usize,
    pub(crate) readers: [u64; 2],
}

pub(crate) struct Span {
    pub(crate) from: u64,
    pub(crate) to: u64,
    pub(crate) len: u64,
}

/// Pack only changed entries into the upload buffer, joining adjacent
/// destination entries into one CopyBufferRegion.
fn pack(pending: BTreeMap<u32, [u32; 2]>, mut write: impl FnMut(usize, [u32; 2])) -> Vec<Span> {
    let mut spans: Vec<Span> = Vec::new();
    let entry_bytes = ENTRY_BYTES as u64;
    for (index, (page, entry)) in pending.into_iter().enumerate() {
        write(index, entry);
        let to = u64::from(page) * entry_bytes;
        if let Some(last) = spans.last_mut()
            && last.to + last.len == to
        {
            last.len += entry_bytes;
        } else {
            spans.push(Span { from: index as u64 * entry_bytes, to, len: entry_bytes });
        }
    }
    spans
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_latest_entries_are_packed_and_neighbours_are_joined() {
        let mut state = State::default();
        state.update(7, [4, 0x20000]);
        state.update(2, [1, 0]);
        state.update(3, [2, 0]);
        state.update(7, [0, 0]);
        let mut written = Vec::new();
        let spans = pack(state.pending, |i, words| {
            assert_eq!(i, written.len());
            written.push(words);
        });
        assert_eq!(written, [[1, 0], [2, 0], [0, 0]]);
        assert_eq!(spans.iter().map(|s| (s.from, s.to, s.len)).collect::<Vec<_>>(), [(0, 16, 16), (16, 56, 8)]);
    }

    #[test]
    fn reusing_a_version_keeps_queued_clears_and_removes_stale_pages() {
        let mut state = State::default();
        state.update(1, [1, 0]);
        state.update(2, [2, 0]);
        state.update(2, [0, 0]);
        state.readers = [4, 8];
        let entries = [0, 0, 0, 0, 0, 0, 3, 0x10000];
        state.reseed(&BTreeSet::from([3]), &entries);
        assert_eq!(state.pending, BTreeMap::from([(1, [0, 0]), (2, [0, 0]), (3, [3, 0x10000])]));
        assert_eq!(state.readers, [0, 0]);
    }

    #[test]
    #[ignore = "requires a native D3D12 device; runs the real host submission path"]
    fn submitted_lists_get_their_own_staged_directory_and_latest_updates() {
        use windows::Win32::Graphics::Direct3D12::{
            D3D12_HEAP_PROPERTIES, D3D12_HEAP_TYPE_DEFAULT, D3D12_RANGE,
        };

        let host = crate::host::host().expect("D3D12 device");
        if std::env::var_os("LARP_CPU_VISIBLE_VRAM").is_some_and(|value| value == "0") {
            assert!(host.card_mapped_buffer(Pool::Bind, 4096).is_none());
        }
        let title_heap = crate::descriptor::test_view_heap();
        let heap = title_heap.host().expect("shader-visible heap");
        let old = StagedDirectory::new(host, heap).expect("first directory");
        let new = StagedDirectory::new(host, heap).expect("second directory");
        assert_ne!(old.base, new.base);
        assert_ne!(old.gpu, new.gpu);

        let readback = |directory: &Arc<StagedDirectory>| {
            let mut properties = D3D12_HEAP_PROPERTIES::default();
            // SAFETY: a live committed buffer and writable output.
            unsafe { directory.buffer.GetHeapProperties(Some(&mut properties), None) }.unwrap();
            assert_eq!(properties.Type, D3D12_HEAP_TYPE_DEFAULT);
            let size = 3 * ENTRY_BYTES;
            let result = host.read_back_buffer(Pool::ReadBack, size as u64).expect("readback buffer");
            let list = host.new_list().expect("reader list");
            list.use_staged_directory(directory);
            list.keep(&result);
            // SAFETY: an open list and live buffers; the source has at
            // least three entries, and the destination was sized for them.
            unsafe { list.list.CopyBufferRegion(&result, 0, &directory.buffer, 0, size as u64) };
            list.close();
            host.execute(&[&list]);
            // SAFETY: the synchronous submission has finished writing the
            // entire range. The CPU reads it but does not write to it.
            let words = unsafe {
                let mut data = std::ptr::null_mut();
                result.Map(0, Some(&D3D12_RANGE { Begin: 0, End: size }), Some(&mut data)).unwrap();
                let words = data.cast::<[[u32; 2]; 3]>().read_unaligned();
                result.Unmap(0, Some(&D3D12_RANGE::default()));
                words
            };
            list.release();
            words
        };

        old.reseed(&BTreeSet::from([1, 2]), &[0, 0, 4, 0x10000, 5, 0x20000]);
        new.reseed(&BTreeSet::from([1]), &[0, 0, 9, 0x30000]);
        assert_eq!(readback(&old), [[0, 0], [4, 0x10000], [5, 0x20000]]);
        assert_eq!(readback(&new), [[0, 0], [9, 0x30000], [0, 0]]);
        old.changed(&mut BTreeSet::from([2]), &[0, 0, 4, 0x10000, 0, 0]);
        assert_eq!(readback(&old), [[0, 0], [4, 0x10000], [0, 0]]);
        assert_eq!(readback(&new), [[0, 0], [9, 0x30000], [0, 0]]);
    }
}
