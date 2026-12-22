/* Project settings for STM32-common (trident), from stm32common_config.example.h;
 * this file is the project's own, stm32common.py never overwrites it. */
#ifndef STM32COMMON_CONFIG_H
#define STM32COMMON_CONFIG_H

/* --- greeting (SPEC.md section 2) --- */

/* Project URL and hardware revision, shown in the greeting. */
#define PROJECT_URL "https://github.com/kiu/trident"
#define BOARD_REV "A"

/* 1: the board has USB (ST USB device library): the greeting shows its USB serial number. */
#define GREETING_USB_SERIAL 0

/* --- log (SPEC.md section 1) --- */

/* The project's categories, upper case, as LOG_<NAME> in the code. LOG_NONE, LOG_BOOT and (with
 * the RTC) LOG_RTC are built in. */
#define LOG_CATEGORIES X(STATE) X(POWER) X(ACTION)

/* Lowest level compiled in; calls below it cost no flash. */
#define LOG_LEVEL_BUILD LOG_LEVEL_DEBUG

/* Longest line in characters, line end included. */
#define LOG_LINE_MAX 120

/* 1: the board has an RTC and the project provides log_rtc_read() (see log.h). */
#define LOG_RTC_ENABLED 0

/* Outputs, one or more. USART1 TX on PC14 (J6 pin 6), 115200 8N1. */
#define LOG_OUT_UART 1
#define LOG_UART_HANDLE huart1
#define LOG_OUT_SWO 0
#define LOG_OUT_CDC 0

#endif
