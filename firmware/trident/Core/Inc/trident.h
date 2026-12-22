/* Trident distribution board: switches the three Bitaxe loads on and off one after another. */
#ifndef TRIDENT_H
#define TRIDENT_H

void trident_init(void); /* once, after the CubeMX init */
void trident_poll(void); /* from the main loop, as often as possible */

#endif
