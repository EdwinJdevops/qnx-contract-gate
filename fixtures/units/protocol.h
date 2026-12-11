#ifndef QCG_PROTOCOL_H
#define QCG_PROTOCOL_H
#include <stdint.h>
typedef struct { uint32_t channel; uint32_t setpoint; } qcg_payload;
#define QCG_CONTRACT "qcg.simulated-controller.apply"
#define QCG_REVISION "v2-units"
#define QCG_OPERATION "apply"
#define QCG_DIRECTION "tofrom"
#define QCG_DCMD __DIOTF(_DCMD_MISC, 0x54, qcg_payload)
#define QCG_FIELDS(X) X(channel, "channel-id") X(setpoint, "millivolts")
#endif
