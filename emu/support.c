/* Memory and logging callbacks libtilemcore expects from its host (plain libc versions of TilEm's gui/memory.c). */
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <string.h>
#include "tilem.h"

void tilem_free(void *p) { free(p); }
void *tilem_malloc(size_t s) { void *p = malloc(s ? s : 1); if (!p) abort(); return p; }
void *tilem_realloc(void *p, size_t s) { p = realloc(p, s ? s : 1); if (!p) abort(); return p; }
void *tilem_try_malloc(size_t s) { return malloc(s ? s : 1); }
void *tilem_malloc0(size_t s) { void *p = tilem_malloc(s); memset(p, 0, s); return p; }
void *tilem_try_malloc0(size_t s) { return calloc(1, s ? s : 1); }
void *tilem_malloc_atomic(size_t s) { return tilem_malloc(s); }
void *tilem_try_malloc_atomic(size_t s) { return tilem_try_malloc(s); }

static int quiet_count = 0;

static void logv(TilemCalc *calc, const char *kind, const char *msg, va_list ap)
{
	if (++quiet_count > 200) return; /* keep the log short */
	fprintf(stderr, "x%c: %s", calc->hw.model_id, kind);
	vfprintf(stderr, msg, ap);
	fputc('\n', stderr);
}

void tilem_message(TilemCalc *calc, const char *msg, ...)
{
	va_list ap; va_start(ap, msg); logv(calc, "", msg, ap); va_end(ap);
}

void tilem_warning(TilemCalc *calc, const char *msg, ...)
{
	va_list ap; va_start(ap, msg); logv(calc, "WARNING: ", msg, ap); va_end(ap);
}

void tilem_internal(TilemCalc *calc, const char *msg, ...)
{
	va_list ap; va_start(ap, msg); logv(calc, "INTERNAL ERROR: ", msg, ap); va_end(ap);
}
