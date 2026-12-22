/* Trident state machine.
 *
 * BOOT       3 s wait after power-on, LED off, all loads off
 * OFF        all loads off, LED on 1 s every 5 s
 * RAMP_UP    one load on every 3 s (1, 2, 3), LED flashes every 1 s
 * ON         all loads on, LED steady on
 * RAMP_DOWN  one load off every 3 s (3, 2, 1), LED flashes every 0.5 s
 *
 * A button press (held for BTN_HOLD_MS) starts RAMP_UP from OFF, RAMP_DOWN from ON, and turns a
 * running ramp around. Two load changes are always at least RAMP_STEP_MS apart: a ramp started
 * from OFF/ON switches its first load right away, a turned-around ramp waits for the rest.
 * Loads are the relays K1-K3 (via the ULN2003).
 */
#include "trident.h"
#include "common/greeting.h"
#include "common/log.h"
#include "main.h"

#define BOOT_WAIT_MS 3000u
#define RAMP_STEP_MS 3000u
#define BTN_HOLD_MS 100u    /* pressed this long without a break counts as one press */
#define BTN_RELEASE_MS 50u  /* released this long before the next press can count */
#define LOADS 3

extern IWDG_HandleTypeDef hiwdg;

typedef enum { ST_BOOT, ST_OFF, ST_RAMP_UP, ST_ON, ST_RAMP_DOWN } state_t;

static const char *const state_name[] = {"BOOT", "OFF", "RAMP_UP", "ON", "RAMP_DOWN"};

static const struct {
    GPIO_TypeDef *port;
    uint16_t pin;
} load_pin[LOADS] = {
    {LOAD1_EN_GPIO_Port, LOAD1_EN_Pin}, /* K1, RL01_TRIG, PA6 */
    {LOAD2_EN_GPIO_Port, LOAD2_EN_Pin}, /* K2, RL02_TRIG, PA5 */
    {LOAD3_EN_GPIO_Port, LOAD3_EN_Pin}, /* K3, RL03_TRIG, PA4 */
};

static state_t state = ST_BOOT;
static uint32_t state_since; /* tick when the state was entered (LED phase) */
static uint32_t last_step;   /* tick of the last ramp step */
static int loads_on;         /* loads 1..loads_on are on */

static uint32_t btn_low_since, btn_high_since;
static int btn_low, btn_armed; /* armed: released long enough, the next hold counts */

static void set_state(state_t s)
{
    log_info(LOG_STATE, "Switched state from %s to %s", state_name[state], state_name[s]);
    state = s;
    state_since = HAL_GetTick();
}

/* switch the next load on (RAMP_UP) or off (RAMP_DOWN); finish the ramp after the last one */
static void ramp_step(void)
{
    last_step = HAL_GetTick();
    if (state == ST_RAMP_UP && loads_on < LOADS) {
        HAL_GPIO_WritePin(load_pin[loads_on].port, load_pin[loads_on].pin, GPIO_PIN_SET);
        loads_on++;
        log_info(LOG_POWER, "Load %d turned on (%d/%d)", loads_on, loads_on, LOADS);
        if (loads_on == LOADS)
            set_state(ST_ON);
    } else if (state == ST_RAMP_DOWN && loads_on > 0) {
        loads_on--;
        HAL_GPIO_WritePin(load_pin[loads_on].port, load_pin[loads_on].pin, GPIO_PIN_RESET);
        log_info(LOG_POWER, "Load %d turned off (%d/%d)", loads_on + 1, loads_on, LOADS);
        if (loads_on == 0)
            set_state(ST_OFF);
    }
}

/* two load changes are always at least RAMP_STEP_MS apart, also when a ramp is turned around */
static void start_ramp(state_t s)
{
    set_state(s);
    if (HAL_GetTick() - last_step >= RAMP_STEP_MS)
        ramp_step();
}

/* returns 1 once per press: low for BTN_HOLD_MS, after being high for BTN_RELEASE_MS */
static int button_pressed(uint32_t now)
{
    int low = HAL_GPIO_ReadPin(BTN_GPIO_Port, BTN_Pin) == GPIO_PIN_RESET;
    if (low && !btn_low)
        btn_low_since = now;
    if (!low && btn_low)
        btn_high_since = now;
    btn_low = low;

    if (!low && now - btn_high_since >= BTN_RELEASE_MS)
        btn_armed = 1;
    if (low && btn_armed && now - btn_low_since >= BTN_HOLD_MS) {
        btn_armed = 0;
        return 1;
    }
    return 0;
}

static void update_led(uint32_t now)
{
    uint32_t t = now - state_since;
    int on;
    switch (state) {
    case ST_OFF:       on = t % 5000u < 1000u; break;
    case ST_RAMP_UP:   on = t % 1000u < 500u; break;
    case ST_ON:        on = 1; break;
    case ST_RAMP_DOWN: on = t % 500u < 250u; break;
    default:           on = 0; break;
    }
    HAL_GPIO_WritePin(BTN_LED_GPIO_Port, BTN_LED_Pin, on ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

void trident_init(void)
{
    /* CubeMX init already set all loads and the LED low; the button starts disarmed, so a button
       held at power-up has to be released first */
    state_since = HAL_GetTick();
    btn_high_since = state_since;
}

void trident_poll(void)
{
    uint32_t now = HAL_GetTick(); /* 32 bit is fine for differences, they survive the wrap */
    HAL_IWDG_Refresh(&hiwdg);
    log_poll();

    int pressed = button_pressed(now);

    switch (state) {
    case ST_BOOT:
        if (now - state_since >= BOOT_WAIT_MS) {
            greeting(); /* STM32-common boot banner: URL, build, reset cause, UID, clock */
            set_state(ST_OFF);
        }
        pressed = 0; /* presses during the boot wait don't count */
        break;
    case ST_OFF:
    case ST_ON:
        break;
    case ST_RAMP_UP:
    case ST_RAMP_DOWN:
        if (now - last_step >= RAMP_STEP_MS)
            ramp_step();
        break;
    }

    if (pressed) {
        log_info(LOG_ACTION, "Button pressed");
        if (state == ST_OFF || state == ST_RAMP_DOWN)
            start_ramp(ST_RAMP_UP);
        else
            start_ramp(ST_RAMP_DOWN);
    }

    update_led(now);
}
