// Debounce and ambiguity rule for the note buttons. No hardware access, so it
// can be tested on a computer.
//
// Bit order: 0 = C, 1 = D, 2 = E, 3 = F, 4 = G, 5 = A, 6 = B, 7 = high C.
// Even bits are on ROW_A, odd bits on ROW_B. Bits 0-1, 2-3, 4-5 and 6-7 share
// a COL.
#pragma once

#include <stdint.h>

// True if two or more COLs read both of their notes (circuit.md, section 2).
inline bool isAmbiguous(uint8_t raw) {
  const uint8_t fullCols = raw & (raw >> 1) & 0x55;
  return (fullCols & (fullCols - 1)) != 0;
}

class NoteLogic {
 public:
  NoteLogic(uint8_t pressFrames, uint8_t releaseFrames, bool hasDiodes)
      : pressFrames_(pressFrames),
        releaseFrames_(releaseFrames),
        hasDiodes_(hasDiodes) {}

  // Call once per matrix frame. Returns the accepted notes.
  uint8_t update(uint8_t raw) {
    // Judged on the undebounced reading, so that a false note seen for one
    // frame while a button closes is never accepted.
    const bool blockNew = !hasDiodes_ && isAmbiguous(raw);

    for (uint8_t n = 0; n < 8; n++) {
      const uint8_t bit = static_cast<uint8_t>(1u << n);
      const bool down = (raw & bit) != 0;

      if (active_ & bit) {
        if (down) {
          count_[n] = 0;
        } else if (++count_[n] >= releaseFrames_) {
          active_ = static_cast<uint8_t>(active_ & ~bit);
          count_[n] = 0;
        }
      } else {
        if (!down || blockNew) {
          count_[n] = 0;
        } else if (++count_[n] >= pressFrames_) {
          active_ = static_cast<uint8_t>(active_ | bit);
          count_[n] = 0;
        }
      }
    }
    return active_;
  }

 private:
  const uint8_t pressFrames_;
  const uint8_t releaseFrames_;
  const bool hasDiodes_;
  uint8_t active_ = 0;
  uint8_t count_[8] = {0, 0, 0, 0, 0, 0, 0, 0};
};
