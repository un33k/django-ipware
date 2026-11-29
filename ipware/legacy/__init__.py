"""Frozen django-ipware 7.x behavior.

``ip.py`` is the 7.x ``get_client_ip`` (including the non-strict option from
#122), changed in one line only: it imports python-ipware's frozen v3 engine
(``python_ipware.legacy.engine.IpWare``) so results stay exactly as in 7.x.
It uses the engine module directly rather than ``LegacyIpWare``, whose
deprecation warning would point inside this package; django-ipware raises its
own warning at the caller (see ``ipware.ip``). The python-ipware major version
is pinned, so that module path is stable.

Deprecated: select it with ``algorithm="legacy"`` or ``IPWARE_ALGORITHM =
"legacy"``; it will be removed in a future major release.
"""

from .ip import get_client_ip

__all__ = ["get_client_ip"]
