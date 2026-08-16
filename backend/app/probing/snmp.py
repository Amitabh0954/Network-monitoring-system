import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from pysnmp.hlapi.v3arch.asyncio import (
    CommunityData,
    ContextData,
    ObjectIdentity,
    ObjectType,
    SnmpEngine,
    UdpTransportTarget,
    get_cmd,
)

# Numeric OIDs (no MIB compilation needed). ifIndex 1 is the first interface —
# fine for the single-interface devices this MVP targets.
OID_SYS_UPTIME = "1.3.6.1.2.1.1.3.0"
OID_IF_OPER_STATUS = "1.3.6.1.2.1.2.2.1.8.1"
OID_IF_IN_ERRORS = "1.3.6.1.2.1.2.2.1.14.1"
OID_IF_OUT_ERRORS = "1.3.6.1.2.1.2.2.1.20.1"
OID_IF_IN_DISCARDS = "1.3.6.1.2.1.2.2.1.13.1"
OID_IF_HC_IN_OCTETS = "1.3.6.1.2.1.31.1.1.1.6.1"
OID_IF_HC_OUT_OCTETS = "1.3.6.1.2.1.31.1.1.1.10.1"
OID_HR_PROCESSOR_LOAD = "1.3.6.1.2.1.25.3.3.1.2.1"

OPER_STATUS_LABELS = {1: "up", 2: "down", 3: "testing", 4: "unknown", 5: "dormant", 6: "not_present", 7: "lower_layer_down"}


@dataclass
class SnmpProbeResult:
    device_id: uuid.UUID
    is_reachable: bool
    if_oper_status: str | None = None
    if_in_octets: int | None = None
    if_out_octets: int | None = None
    if_in_errors: int | None = None
    if_out_errors: int | None = None
    if_in_discards: int | None = None
    cpu_pct: float | None = None
    error_message: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


def _int_or_none(varbind) -> int | None:
    value = varbind[1]
    if value.__class__.__name__ in ("NoSuchInstance", "NoSuchObject", "NoSuchOid"):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


async def probe_snmp(
    device_id: uuid.UUID, ip: str, community: str = "public", port: int = 161, timeout: float = 2.0
) -> SnmpProbeResult:
    oids = [
        OID_SYS_UPTIME,
        OID_IF_OPER_STATUS,
        OID_IF_IN_ERRORS,
        OID_IF_OUT_ERRORS,
        OID_IF_IN_DISCARDS,
        OID_IF_HC_IN_OCTETS,
        OID_IF_HC_OUT_OCTETS,
        OID_HR_PROCESSOR_LOAD,
    ]

    try:
        error_indication, error_status, error_index, var_binds = await get_cmd(
            SnmpEngine(),
            CommunityData(community, mpModel=1),
            await UdpTransportTarget.create((ip, port), timeout=timeout, retries=0),
            ContextData(),
            *[ObjectType(ObjectIdentity(oid)) for oid in oids],
        )
    except Exception as exc:
        return SnmpProbeResult(device_id=device_id, is_reachable=False, error_message=str(exc))

    if error_indication:
        return SnmpProbeResult(device_id=device_id, is_reachable=False, error_message=str(error_indication))
    if error_status:
        return SnmpProbeResult(device_id=device_id, is_reachable=False, error_message=str(error_status.prettyPrint()))

    (_uptime, oper_status, in_errors, out_errors, in_discards, in_octets, out_octets, cpu_load) = var_binds

    oper_status_val = _int_or_none(oper_status)

    return SnmpProbeResult(
        device_id=device_id,
        is_reachable=True,
        if_oper_status=OPER_STATUS_LABELS.get(oper_status_val, "unknown") if oper_status_val is not None else None,
        if_in_errors=_int_or_none(in_errors),
        if_out_errors=_int_or_none(out_errors),
        if_in_discards=_int_or_none(in_discards),
        if_in_octets=_int_or_none(in_octets),
        if_out_octets=_int_or_none(out_octets),
        cpu_pct=float(_int_or_none(cpu_load)) if _int_or_none(cpu_load) is not None else None,
    )
