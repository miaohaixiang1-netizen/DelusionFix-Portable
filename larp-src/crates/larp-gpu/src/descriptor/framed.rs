//! Bounded names for transient placed buffer views, adapted from the
//! GPL-3.0-or-later CNF extras `VIEW_SHAPES` patch (67a25de baseline).
//! Persistent views still use the ordinary shape table. A recycled slot's
//! epoch never names a different view for an older descriptor record.

use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering::Relaxed};
use std::sync::{Mutex, OnceLock};

use super::{PLACED_ADDRESS_BITS, SHAPES, View};

pub(super) const SHAPE: u32 = (SHAPES - 1) as u32;
const SLOT_BITS: u32 = 20;
const SLOTS: usize = 1 << SLOT_BITS;
const MAX_EPOCH: u32 = (1 << (PLACED_ADDRESS_BITS - SLOT_BITS)) - 1;
const AGE: u64 = 300;
const STRIPES: usize = 256;

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum Mode {
    Off,
    Report,
    Live,
}

pub(super) fn mode() -> Mode {
    static MODE: OnceLock<Mode> = OnceLock::new();
    *MODE.get_or_init(|| {
        let value = std::env::var("LARP_VIEW_SHAPES").unwrap_or_default();
        match value.trim() {
            "report" => Mode::Report,
            "1" | "on" => Mode::Live,
            _ => Mode::Off,
        }
    })
}

#[derive(Default)]
struct Slot {
    epoch: u32,
    used: u64,
    view: Option<View>,
}

impl Slot {
    fn put(&mut self, view: &View, frame: u64) -> Option<u32> {
        if self.epoch == MAX_EPOCH || (self.epoch != 0 && frame.saturating_sub(self.used) < AGE) {
            return None;
        }
        self.epoch += 1;
        self.used = frame;
        self.view = Some(view.clone());
        Some(self.epoch)
    }

    fn touch(&mut self, epoch: u32, frame: u64) -> Option<&View> {
        if self.epoch != epoch {
            return None;
        }
        self.used = self.used.max(frame);
        self.view.as_ref()
    }
}

static RING: [Mutex<Vec<Slot>>; STRIPES] = [const { Mutex::new(Vec::new()) }; STRIPES];
static CURSOR: AtomicUsize = AtomicUsize::new(0);
static LIMIT: AtomicUsize = AtomicUsize::new(1 << 18);
static CANDIDATES: AtomicU64 = AtomicU64::new(0);
static NAMED: AtomicU64 = AtomicU64::new(0);
static BUSY: AtomicU64 = AtomicU64::new(0);
static EXPIRED: AtomicU64 = AtomicU64::new(0);

/// Shapes seen in eight distinct frames use the permanent table. A fingerprint
/// collision changes only which storage is used, never which view is resolved.
pub(super) fn recurring(hash: u64, frame: u64) -> bool {
    const SEEN: usize = 1 << 20;
    static ENTRIES: [AtomicU64; SEEN] = [const { AtomicU64::new(0) }; SEEN];
    let entry = &ENTRIES[(hash >> 8) as usize & (SEEN - 1)];
    let fingerprint = hash & 0xffff_ffff_0000_0000;
    let frame = frame & 0xff_ffff;
    let mut old = entry.load(Relaxed);
    loop {
        let mut count = (old >> 24) & 0xff;
        if count == 0 || old & 0xffff_ffff_0000_0000 != fingerprint {
            count = 1;
        } else if old & 0xff_ffff != frame {
            count = (count + 1).min(8);
        }
        let new = fingerprint | (count << 24) | frame;
        if new == old {
            return count >= 8;
        }
        match entry.compare_exchange_weak(old, new, Relaxed, Relaxed) {
            Ok(_) => return count >= 8,
            Err(current) => old = current,
        }
    }
}

pub(super) fn name(view: &View, frame: u64, mode: Mode) -> Option<u64> {
    CANDIDATES.fetch_add(1, Relaxed);
    if mode != Mode::Live {
        return None;
    }
    for attempt in 0..192 {
        let limit = LIMIT.load(Relaxed);
        if attempt != 0 && attempt % 64 == 0 && limit < SLOTS {
            let _ = LIMIT.compare_exchange(limit, limit * 2, Relaxed, Relaxed);
        }
        let index = CURSOR.fetch_add(1, Relaxed) % limit;
        let mut stripe = RING[index % STRIPES]
            .lock()
            .unwrap_or_else(|e| e.into_inner());
        let slot = index / STRIPES;
        if stripe.len() <= slot {
            stripe.resize_with(slot + 1, Slot::default);
        }
        if let Some(epoch) = stripe[slot].put(view, frame) {
            NAMED.fetch_add(1, Relaxed);
            return Some(u64::from(epoch) << SLOT_BITS | index as u64);
        }
    }
    BUSY.fetch_add(1, Relaxed);
    None
}

fn with_view<T>(name: u64, read: impl FnOnce(&View) -> T) -> Option<T> {
    let index = name as usize & (SLOTS - 1);
    let epoch = (name >> SLOT_BITS) as u32;
    let mut stripe = RING[index % STRIPES]
        .lock()
        .unwrap_or_else(|e| e.into_inner());
    let result = stripe
        .get_mut(index / STRIPES)
        .and_then(|slot| slot.touch(epoch, crate::frame::current()))
        .map(read);
    drop(stripe);
    if result.is_none() && EXPIRED.fetch_add(1, Relaxed) == 0 {
        tracing::warn!("LARP_VIEW_SHAPES: an old descriptor referenced a recycled slot");
    }
    result
}

pub(super) fn view(name: u64) -> Option<View> {
    with_view(name, View::clone)
}

pub(super) fn touch(name: u64) {
    // A valid carried descriptor already has its host view; just note the use.
    let _ = with_view(name, |_| ());
}

pub(super) fn report() {
    static LAST: AtomicU64 = AtomicU64::new(0);
    let frame = crate::frame::current();
    let last = LAST.load(Relaxed);
    if mode() == Mode::Off
        || frame.saturating_sub(last) < 600
        || LAST
            .compare_exchange(last, frame, Relaxed, Relaxed)
            .is_err()
    {
        return;
    }
    let permanent_shapes = super::VIEWS
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .shapes;
    tracing::info!(
        frame,
        candidates = CANDIDATES.load(Relaxed),
        named = NAMED.load(Relaxed),
        fallback = BUSY.load(Relaxed),
        expired = EXPIRED.load(Relaxed),
        permanent_shapes,
        "placed-view shapes (LARP_VIEW_SHAPES; expired must stay zero)"
    );
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reads_refresh_lifetime_and_old_epochs_never_resolve() {
        let mut slot = Slot::default();
        let first = View::Placed(false, [1; 14], [2; 16]);
        let second = View::Placed(false, [3; 14], [4; 16]);
        let first_epoch = slot.put(&first, 1).unwrap();
        assert!(slot.touch(first_epoch, 50) == Some(&first));
        assert_eq!(slot.put(&second, 349), None);
        let second_epoch = slot.put(&second, 350).unwrap();
        assert!(slot.touch(first_epoch, 350).is_none());
        assert!(slot.touch(second_epoch, 350) == Some(&second));
        slot.epoch = MAX_EPOCH;
        assert_eq!(slot.put(&first, 1000), None);
    }
}
