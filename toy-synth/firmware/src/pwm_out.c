// C rather than C++ because it uses ESP-IDF low-level headers.
#include "pwm_out.h"

#include "driver/ledc.h"
#include "esp_attr.h"
#include "hal/ledc_ll.h"
#include "soc/ledc_struct.h"

#define PWM_MODE LEDC_LOW_SPEED_MODE
#define PWM_TIMER LEDC_TIMER_0
#define PWM_CHANNEL LEDC_CHANNEL_0

bool pwmOutBegin(int gpio, uint32_t hz, uint32_t bits, uint32_t duty) {
  const ledc_timer_config_t timer = {
      .speed_mode = PWM_MODE,
      .duty_resolution = (ledc_timer_bit_t)bits,
      .timer_num = PWM_TIMER,
      .freq_hz = hz,
      .clk_cfg = LEDC_USE_APB_CLK,
  };
  if (ledc_timer_config(&timer) != ESP_OK) {
    return false;
  }
  const ledc_channel_config_t channel = {
      .gpio_num = gpio,
      .speed_mode = PWM_MODE,
      .channel = PWM_CHANNEL,
      .intr_type = LEDC_INTR_DISABLE,
      .timer_sel = PWM_TIMER,
      .duty = duty,
      .hpoint = 0,
  };
  return ledc_channel_config(&channel) == ESP_OK;
}

// The same steps as ledc_set_duty() and ledc_update_duty(), without their
// checks and locks.
void IRAM_ATTR pwmOutWrite(uint32_t duty) {
  ledc_ll_set_duty_int_part(&LEDC, PWM_MODE, PWM_CHANNEL, duty);
  ledc_ll_set_duty_start(&LEDC, PWM_MODE, PWM_CHANNEL, true);
  ledc_ll_ls_channel_update(&LEDC, PWM_MODE, PWM_CHANNEL);
}
