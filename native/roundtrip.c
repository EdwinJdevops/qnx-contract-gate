/* A memory-layout experiment. This program does not perform IPC or access a device. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "protocol.h"

static int nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

int main(int argc, char **argv) {
    qcg_payload payload;
    unsigned char *bytes = (unsigned char *)&payload;
    memset(&payload, 0, sizeof(payload));
    if (argc == 2 && strcmp(argv[1], "emit") == 0) {
        payload.channel = 2;
        payload.setpoint = 7;
        for (size_t i = 0; i < sizeof(payload); ++i) printf("%02x", bytes[i]);
        putchar('\n');
        return ferror(stdout) ? 1 : 0;
    }
    if (argc != 3 || strcmp(argv[1], "decode") != 0 || strlen(argv[2]) != 2 * sizeof(payload)) {
        fputs("usage: roundtrip emit | roundtrip decode HEX\n", stderr);
        return 2;
    }
    for (size_t i = 0; i < sizeof(payload); ++i) {
        int high = nibble(argv[2][2 * i]), low = nibble(argv[2][2 * i + 1]);
        if (high < 0 || low < 0) {
            fputs("invalid hexadecimal input\n", stderr);
            return 2;
        }
        bytes[i] = (unsigned char)((high << 4) | low);
    }
    printf("{\"channel\":%lld,\"setpoint\":%lld}\n", (long long)payload.channel, (long long)payload.setpoint);
    return ferror(stdout) ? 1 : 0;
}
