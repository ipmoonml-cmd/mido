import base64
import os

import ipaddress

import struct
import sys

from telethon.sessions.string import _STRUCT_PREFORMAT, CURRENT_VERSION, StringSession

from ..core.logger import logging

# https://github.com/pyrogram/pyrogram/blob/master/docs/source/faq/what-are-the-ip-addresses-of-telegram-data-centers.rst
_PYRO_FORM = {351: ">B?256sI?", 356: ">B?256sQ?", 362: ">BI?256sQ?"}

LOGS = logging.getLogger("Mido")

DC_IPV4 = {
    1: "149.154.175.53",
    2: "149.154.167.51",
    3: "149.154.175.100",
    4: "149.154.167.91",
    5: "91.108.56.130",
}


def _normalize_telethon_session(session):
    """Convert a 369-char Telethon session whose DC IP is stored as a
    length-prefixed ASCII string (e.g. b'\\x00\\x0e149.154.175.53')
    to the standard 353-char form (4 packed IP bytes). Returns None
    when the layout does not match, so the caller keeps the original."""
    try:
        raw = base64.urlsafe_b64decode(session[1:] + "=" * (-len(session[1:]) % 4))
        if len(raw) != 275:
            return None
        dc_id = raw[0]
        ip_len = struct.unpack(">H", raw[1:3])[0]
        if 3 + ip_len + 2 + 256 != len(raw):
            return None
        ip = ipaddress.ip_address(raw[3:3 + ip_len].decode("ascii"))
        if ip.version != 4:
            return None
        port = struct.unpack(">H", raw[3 + ip_len:5 + ip_len])[0]
        auth_key = raw[5 + ip_len:5 + ip_len + 256]
        return CURRENT_VERSION + base64.urlsafe_b64encode(
            struct.pack(_STRUCT_PREFORMAT.format(4), dc_id, ip.packed, port, auth_key)
        ).decode("ascii")
    except Exception:
        return None


def bothseesion(session, logger=LOGS, _exit=True):
    if session:
        # Telethon Code
        if session.startswith(CURRENT_VERSION):
            session = session.strip()
            if len(session) == 369:
                session = _normalize_telethon_session(session) or session
            if len(session) != 353:
                logger.exception("عذراً .. كود جلسة تيليثون غير صحيح قم بالتأكـد منه")
                sys.exit()
            return StringSession(session)
        # Pyrogram Code
        elif len(session) in _PYRO_FORM.keys():
            if len(session) in [351, 356]:
                dc_id, _, auth_key, _, _ = struct.unpack(
                    _PYRO_FORM[len(session)],
                    base64.urlsafe_b64decode(session + "=" * (-len(session) % 4)),
                )
            else:
                dc_id, _, _, auth_key, _, _ = struct.unpack(
                    _PYRO_FORM[len(session)],
                    base64.urlsafe_b64decode(session + "=" * (-len(session) % 4)),
                )
            return StringSession(
                CURRENT_VERSION
                + base64.urlsafe_b64encode(
                    struct.pack(
                        _STRUCT_PREFORMAT.format(4),
                        dc_id,
                        ipaddress.ip_address(DC_IPV4[dc_id]).packed,
                        443,
                        auth_key,
                    )
                ).decode("ascii")
            )
        else:
            logger.exception("عذراً .. كود جلسة تيليثون غير صحيح قم بالتأكـد منه")
            if _exit:
                sys.exit()
    logger.exception("عذراً .. لم يتم ايجاد كود جلسة تيرمكس لذلك توقفت العملية")
    if _exit:
        sys.exit()
