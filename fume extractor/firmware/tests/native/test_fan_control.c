#include <stdio.h>
#include <stdlib.h>

#include "fan_control.h"

static int failures;

#define CHECK_EQ(actual, expected)                                              \
    do {                                                                        \
        long a_ = (long)(actual), e_ = (long)(expected);                        \
        if (a_ != e_) {                                                         \
            printf("%s:%d: expected %ld, got %ld\n", __FILE__, __LINE__, e_, a_); \
            failures++;                                                         \
        }                                                                       \
    } while (0)

static void off_zone_keeps_fan_off(void)
{
    bool running = false;
    CHECK_EQ(fan_target_duty(0, &running), 0);
    CHECK_EQ(fan_target_duty(40, &running), 0); /* inside hysteresis band */
    CHECK_EQ(running, false);
}

static void turns_on_above_five_percent_at_minimum_running_duty(void)
{
    bool running = false;
    CHECK_EQ(fan_target_duty(52, &running), 128);
    CHECK_EQ(running, true);
}

static void stays_on_in_hysteresis_band_until_below_three_percent(void)
{
    bool running = true;
    CHECK_EQ(fan_target_duty(40, &running), 128);
    CHECK_EQ(running, true);
    CHECK_EQ(fan_target_duty(30, &running), 0);
    CHECK_EQ(running, false);
}

static void full_zone_is_solid_full_duty(void)
{
    bool running = true;
    CHECK_EQ(fan_target_duty(993, &running), 255);
    CHECK_EQ(fan_target_duty(1023, &running), 255);
}

static void middle_of_dial_is_about_seventy_five_percent(void)
{
    bool running = true;
    CHECK_EQ(fan_target_duty(522, &running), 191);
}

static void duty_never_decreases_as_dial_turns_up(void)
{
    bool running = true;
    uint8_t previous = 0;
    for (uint16_t adc = 60; adc <= 1023; adc++) {
        uint8_t duty = fan_target_duty(adc, &running);
        if (duty < previous) {
            printf("duty dropped at adc %u\n", adc);
            failures++;
            return;
        }
        previous = duty;
    }
}

static void ramp_steps_toward_target(void)
{
    CHECK_EQ(fan_ramp_step(0, 128), 1);
    CHECK_EQ(fan_ramp_step(200, 128), 199);
    CHECK_EQ(fan_ramp_step(128, 128), 128);
}

static void ramp_cuts_off_instantly(void)
{
    CHECK_EQ(fan_ramp_step(255, 0), 0);
}

int main(void)
{
    off_zone_keeps_fan_off();
    turns_on_above_five_percent_at_minimum_running_duty();
    stays_on_in_hysteresis_band_until_below_three_percent();
    full_zone_is_solid_full_duty();
    middle_of_dial_is_about_seventy_five_percent();
    duty_never_decreases_as_dial_turns_up();
    ramp_steps_toward_target();
    ramp_cuts_off_instantly();

    if (failures) {
        printf("%d failure(s)\n", failures);
        return EXIT_FAILURE;
    }
    printf("all fan control tests passed\n");
    return EXIT_SUCCESS;
}
