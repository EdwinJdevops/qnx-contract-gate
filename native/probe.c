#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/utsname.h>

#if defined(QCG_EXPECT_QNX)
# if !defined(__QNXNTO__)
#  error "Native mode requires the genuine QNX compiler headers and target."
# endif
# include <devctl.h>
#elif !defined(QCG_FIXTURE)
# error "Select QCG_EXPECT_QNX or QCG_FIXTURE explicitly."
#elif defined(__QNXNTO__)
# error "Host fixtures cannot masquerade as native QNX captures."
#endif

#include "protocol.h"

static void json_string(const char *value) {
    if (value == NULL) {
        fputs("null", stdout);
        return;
    }
    putchar('"');
    for (const unsigned char *p = (const unsigned char *)value; *p; ++p) {
        if (*p == '"' || *p == '\\') {
            putchar('\\');
            putchar(*p);
        } else if (*p < 32) {
            printf("\\u%04x", (unsigned)*p);
        } else {
            putchar(*p);
        }
    }
    putchar('"');
}

#define FIELD_TYPE(value) _Generic((value), uint8_t: "u8", int8_t: "i8", \
    uint16_t: "u16", int16_t: "i16", uint32_t: "u32", int32_t: "i32", \
    uint64_t: "u64", int64_t: "i64", default: "opaque")

int main(void) {
    struct utsname system;
    const uint16_t endian = 1;
    int first = 1;
    if (uname(&system) != 0) {
        perror("uname");
        return 1;
    }
    fputs("{\"schema_version\":1,\"contract\":", stdout);
    json_string(QCG_CONTRACT);
    fputs(",\"revision\":", stdout);
    json_string(QCG_REVISION);
    fputs(",\"compiler\":", stdout);
    json_string(__VERSION__);
    fputs(",\"transport\":{\"operation\":", stdout);
    json_string(QCG_OPERATION);
    fputs(",\"direction\":", stdout);
    json_string(QCG_DIRECTION);
    putchar(',');
#if defined(QCG_EXPECT_QNX)
    _Static_assert(sizeof(qcg_payload) < 16384, "devctl payload size must fit its command encoding");
    printf("\"kind\":\"qnx-devctl\",\"dcmd\":%u},", (unsigned)QCG_DCMD);
#else
    fputs("\"kind\":\"memory-fixture\",\"dcmd\":null},", stdout);
#endif
    fputs("\"target\":{\"os\":", stdout);
    json_string(system.sysname);
    fputs(",\"release\":", stdout);
    json_string(system.release);
    fputs(",\"machine\":", stdout);
    json_string(system.machine);
    fputs(",\"byte_order\":", stdout);
    json_string(*(const unsigned char *)&endian == 1 ? "little" : "big");
#if defined(QCG_EXPECT_QNX)
    fputs(",\"qnx\":true},", stdout);
#else
    fputs(",\"qnx\":false},", stdout);
#endif
    printf("\"layout\":{\"size\":%zu,\"alignment\":%zu,\"fields\":[", sizeof(qcg_payload), _Alignof(qcg_payload));
#define EMIT_FIELD(name, unit_name) do { \
    if (!first) putchar(','); \
    first = 0; \
    fputs("{\"name\":", stdout); \
    json_string(#name); \
    printf(",\"offset\":%zu,\"size\":%zu,\"type\":", offsetof(qcg_payload, name), sizeof(((qcg_payload *)0)->name)); \
    json_string(FIELD_TYPE(((qcg_payload *)0)->name)); \
    fputs(",\"unit\":", stdout); \
    json_string(unit_name); \
    putchar('}'); \
} while (0);
    QCG_FIELDS(EMIT_FIELD)
#undef EMIT_FIELD
    fputs("]}}\n", stdout);
    return ferror(stdout) ? 1 : 0;
}
