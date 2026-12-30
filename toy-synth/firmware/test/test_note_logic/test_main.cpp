// Runs on a computer: pio test -e native
#include <unity.h>

#include "note_logic.h"

namespace {

constexpr uint8_t C = 1, D = 2, E = 4, F_NOTE = 8, G = 16, HIGH_C = 128;

uint8_t run(NoteLogic& logic, uint8_t raw, int frames) {
  uint8_t active = 0;
  for (int i = 0; i < frames; i++) {
    active = logic.update(raw);
  }
  return active;
}

}  // namespace

void setUp() {}
void tearDown() {}

void test_ambiguity_rule() {
  TEST_ASSERT_FALSE(isAmbiguous(0));
  TEST_ASSERT_FALSE(isAmbiguous(C | D));
  TEST_ASSERT_FALSE(isAmbiguous(C | E | G | HIGH_C));
  TEST_ASSERT_TRUE(isAmbiguous(C | D | E | F_NOTE));
  TEST_ASSERT_TRUE(isAmbiguous(0xFF));
}

void test_press_and_release_are_debounced() {
  NoteLogic logic(2, 6, false);
  TEST_ASSERT_EQUAL_UINT8(0, run(logic, C, 1));
  TEST_ASSERT_EQUAL_UINT8(C, run(logic, C, 1));
  TEST_ASSERT_EQUAL_UINT8(C, run(logic, 0, 5));
  TEST_ASSERT_EQUAL_UINT8(0, run(logic, 0, 1));
}

void test_ambiguity_keeps_old_notes_and_ignores_new_ones() {
  NoteLogic logic(2, 6, false);
  run(logic, C | D, 2);
  TEST_ASSERT_EQUAL_UINT8(C | D, run(logic, C | D | E | F_NOTE, 20));
  // D released: C stays, D stops, and E is now known to be real.
  TEST_ASSERT_EQUAL_UINT8(C | E, run(logic, C | E, 6));
}

void test_released_note_stops_during_ambiguity() {
  NoteLogic logic(2, 6, false);
  run(logic, G, 2);
  TEST_ASSERT_EQUAL_UINT8(0, run(logic, C | D | E | F_NOTE, 6));
}

void test_false_note_for_one_frame_is_rejected() {
  NoteLogic logic(2, 6, false);
  run(logic, C | D, 2);
  run(logic, C | D | F_NOTE, 1);  // E closed between the two ROW readings
  TEST_ASSERT_EQUAL_UINT8(C | D, run(logic, C | D | E | F_NOTE, 10));
}

void test_diodes_allow_every_combination() {
  NoteLogic logic(2, 6, true);
  TEST_ASSERT_EQUAL_UINT8(0xFF, run(logic, 0xFF, 2));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_ambiguity_rule);
  RUN_TEST(test_press_and_release_are_debounced);
  RUN_TEST(test_ambiguity_keeps_old_notes_and_ignores_new_ones);
  RUN_TEST(test_released_note_stops_during_ambiguity);
  RUN_TEST(test_false_note_for_one_frame_is_rejected);
  RUN_TEST(test_diodes_allow_every_combination);
  return UNITY_END();
}
