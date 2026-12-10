/*
 * Headless TI-83 Plus capture harness on libtilemcore (TilEm 2.0 emulation core).
 *
 *   harness ROM SCRIPT OUT.rgb [FPS]
 *
 * Boots the ROM as a TI-83 Plus, plays the key script and writes raw RGB24 frames (96x64) at FPS of emulated
 * time. Greyscale is what the LCD shows over time: every pixel is the fraction of the last grey cycle it was on,
 * sampled every SAMPLE_US (the program's cycle is 6 timer interrupts of 8474 us).
 *
 * Script lines: "<ms> down KEY", "<ms> up KEY", "<ms> end", "# comment". KEY: UP DOWN LEFT RIGHT ENTER CLEAR.
 * Also prints "frames N" and per-second stats to stderr.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tilem.h"
#include "scancodes.h"

#define W 96
#define H 64
#define SAMPLE_US 200
#define CYCLE_US (9 * 8474)
#define NS (CYCLE_US / SAMPLE_US)

typedef struct { long t; int down; int key; } Ev;

static int keycode(const char *s)
{
	if (!strcmp(s, "UP")) return TILEM_KEY_UP;
	if (!strcmp(s, "DOWN")) return TILEM_KEY_DOWN;
	if (!strcmp(s, "LEFT")) return TILEM_KEY_LEFT;
	if (!strcmp(s, "RIGHT")) return TILEM_KEY_RIGHT;
	if (!strcmp(s, "ENTER")) return TILEM_KEY_ENTER;
	if (!strcmp(s, "CLEAR")) return TILEM_KEY_CLEAR;
	fprintf(stderr, "bad key %s\n", s);
	exit(2);
}

int main(int argc, char **argv)
{
	if (argc < 4) {
		fprintf(stderr, "usage: harness ROM SCRIPT OUT.rgb [FPS]\n");
		return 2;
	}
	int fps = argc > 4 ? atoi(argv[4]) : 60;
	FILE *rf = fopen(argv[1], "rb");
	if (!rf) { perror(argv[1]); return 1; }
	TilemCalc *calc = tilem_calc_new(TILEM_CALC_TI83P);
	if (tilem_calc_load_state(calc, rf, NULL)) { fprintf(stderr, "rom load failed\n"); return 1; }
	fclose(rf);

	Ev ev[1024];
	int nev = 0;
	long end_ms = -1;
	FILE *sf = fopen(argv[2], "r");
	if (!sf) { perror(argv[2]); return 1; }
	char line[256];
	while (fgets(line, sizeof line, sf)) {
		long t;
		char a[32], k[32];
		if (line[0] == '#' || line[0] == '\n') continue;
		int n = sscanf(line, "%ld %31s %31s", &t, a, k);
		if (n >= 2 && !strcmp(a, "end")) { end_ms = t; continue; }
		if (n == 3) {
			ev[nev].t = t;
			ev[nev].down = !strcmp(a, "down");
			ev[nev].key = keycode(k);
			nev++;
		}
	}
	fclose(sf);
	if (end_ms < 0) { fprintf(stderr, "script has no end\n"); return 2; }

	FILE *out = fopen(argv[3], "wb");
	if (!out) { perror(argv[3]); return 1; }

	static byte ring[NS][W / 8 * H];
	static int sum[W * H];
	memset(ring, 0, sizeof ring);
	memset(sum, 0, sizeof sum);
	int ri = 0;
	byte bits[W / 8 * H];
	static unsigned char rgb[W * H * 3];
	const double off[3] = {176, 188, 166}, on[3] = {24, 28, 26};

	static unsigned prof[65536];
	const char *prof_path = getenv("PROFILE");
	long prof_from = getenv("PROFILE_FROM") ? atol(getenv("PROFILE_FROM")) * 1000L : 0;
	long t_us = 0, next_frame = 0, frame_us = 1000000L / fps;
	int e = 0, frames = 0;
	while (t_us <= end_ms * 1000L) {
		while (e < nev && ev[e].t * 1000L <= t_us) {
			if (ev[e].down) tilem_keypad_press_key(calc, ev[e].key);
			else tilem_keypad_release_key(calc, ev[e].key);
			e++;
		}
		tilem_z80_run_time(calc, SAMPLE_US, NULL);
		t_us += SAMPLE_US;
		if (prof_path && t_us >= prof_from) prof[calc->z80.r.pc.d & 0xFFFF]++;
		/* sample the LCD (blank when off) */
		if (calc->lcd.active)
			(*calc->hw.get_lcd)(calc, bits);
		else
			memset(bits, 0, sizeof bits);
		byte *old = ring[ri];
		for (int i = 0; i < W / 8 * H; i++) {
			byte d = bits[i] ^ old[i];
			if (!d) continue;
			for (int b = 0; b < 8; b++) {
				if (d & (0x80 >> b)) sum[i * 8 + b] += (bits[i] & (0x80 >> b)) ? 1 : -1;
			}
		}
		memcpy(old, bits, sizeof bits);
		ri = (ri + 1) % NS;
		if (t_us % 1000000L == 0) {
			/* program counters at $8A40 (frames) and $8A42 (ticks): RAM page 1 at $8000 */
			const byte *ram1 = calc->mem + 0x84000;
			fprintf(stderr, "t=%lds frames=%d ticks=%d\n", t_us / 1000000L,
			        ram1[0xA40] | ram1[0xA41] << 8, ram1[0xA42] | ram1[0xA43] << 8);
			if (getenv("DUMP")) {
				/* DUMP=addr,len (decimal, $8000-$BFFF): hex bytes each second */
				long a = atol(getenv("DUMP"));
				const char *c = strchr(getenv("DUMP"), ',');
				int n = c ? atoi(c + 1) : 16;
				fprintf(stderr, "  mem");
				for (int k = 0; k < n; k++)
					fprintf(stderr, " %02x", ram1[(a - 0x8000 + k) & 0x3FFF]);
				fprintf(stderr, "\n");
			}
		}
		if (t_us >= next_frame) {
			for (int p = 0; p < W * H; p++) {
				double f = (double)sum[p] / NS;
				for (int c = 0; c < 3; c++) rgb[p * 3 + c] = (unsigned char)(off[c] + (on[c] - off[c]) * f + 0.5);
			}
			fwrite(rgb, 1, sizeof rgb, out);
			frames++;
			next_frame += frame_us;
		}
	}
	fclose(out);
	if (prof_path) {
		FILE *pf = fopen(prof_path, "w");
		for (int a = 0; a < 65536; a++) if (prof[a]) fprintf(pf, "%d %u\n", a, prof[a]);
		fclose(pf);
	}
	fprintf(stderr, "frames %d\n", frames);
	return 0;
}
