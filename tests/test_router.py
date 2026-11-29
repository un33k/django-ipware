"""Algorithm selection: the argument wins, then IPWARE_ALGORITHM, then "modern"."""

import warnings

from django.apps import apps
from django.http import HttpRequest
from django.test import SimpleTestCase, override_settings

import ipware
from ipware import get_client_ip
from ipware.ip import LEGACY_DEPRECATION_MESSAGE

# Legacy returns the private first hop; modern finds the public one.
META = {"HTTP_X_FORWARDED_FOR": "10.0.0.1, 177.139.233.139"}
MODERN = ("177.139.233.139", True)
LEGACY = ("10.0.0.1", False)


def resolve(**kwargs):
    request = HttpRequest()
    request.META = META
    return get_client_ip(request, **kwargs)


class AlgorithmSelection(SimpleTestCase):
    def test_default_is_modern(self):
        self.assertEqual(resolve(), MODERN)

    def test_explicit_algorithms(self):
        self.assertEqual(resolve(algorithm="modern"), MODERN)
        self.assertEqual(resolve(algorithm="legacy"), LEGACY)

    @override_settings(IPWARE_ALGORITHM="modern")
    def test_setting_selects_modern(self):
        self.assertEqual(resolve(), MODERN)

    @override_settings(IPWARE_ALGORITHM="legacy")
    def test_setting_selects_legacy(self):
        self.assertEqual(resolve(), LEGACY)

    @override_settings(IPWARE_ALGORITHM="legacy")
    def test_argument_beats_setting(self):
        self.assertEqual(resolve(algorithm="modern"), MODERN)

    def test_unknown_algorithm_raises(self):
        # "auto" is python-ipware-only; django-ipware documents modern and legacy.
        for value in ("bogus", "auto", "Legacy"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                resolve(algorithm=value)

    @override_settings(IPWARE_ALGORITHM="bogus")
    def test_unknown_algorithm_setting_raises(self):
        with self.assertRaises(ValueError):
            resolve()


class LegacyDeprecation(SimpleTestCase):
    def test_legacy_argument_warns_once_at_caller(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.assertEqual(resolve(algorithm="legacy"), LEGACY)
        # resolve() is the caller of get_client_ip, so the warning points here.
        self.assertEqual([str(w.message) for w in caught], [LEGACY_DEPRECATION_MESSAGE])
        self.assertEqual(caught[0].filename, __file__)

    @override_settings(IPWARE_ALGORITHM="legacy")
    def test_legacy_setting_warns(self):
        with self.assertWarns(DeprecationWarning) as cm:
            resolve()
        self.assertEqual(str(cm.warning), LEGACY_DEPRECATION_MESSAGE)
        self.assertEqual(cm.filename, __file__)

    def test_modern_does_not_warn(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            self.assertEqual(resolve(), MODERN)
            self.assertEqual(resolve(algorithm="modern"), MODERN)


class ProxyHardening(SimpleTestCase):
    """python-ipware 5: with a proxy count, a rejected top header never falls through."""

    def test_rejected_header_does_not_fall_through(self):
        request = HttpRequest()
        request.META = {
            "HTTP_X_FORWARDED_FOR": '", 203.0.113.7, 198.51.100.10',
            "HTTP_CLIENT_IP": "9.9.9.9, 7.7.7.7",
        }
        for strict in (True, False):
            with self.subTest(strict=strict):
                self.assertEqual(get_client_ip(request, proxy_count=1, strict=strict), (None, False))

    @override_settings(IPWARE_META_PROXY_COUNT=1)
    def test_proxy_count_setting_uses_first_header_only(self):
        request = HttpRequest()
        request.META = {"HTTP_X_FORWARDED_FOR": "10.0.0.1, 198.51.100.10", "HTTP_CLIENT_IP": "9.9.9.9, 7.7.7.7"}
        self.assertEqual(get_client_ip(request), ("10.0.0.1", False))

    def test_invalid_hop_keeps_its_position(self):
        request = HttpRequest()
        request.META = {"HTTP_X_FORWARDED_FOR": "9.9.9.9, 8.8.4.4, unknown"}
        self.assertEqual(get_client_ip(request, proxy_count=1, strict=False), ("8.8.4.4", True))


class PublicSurface(SimpleTestCase):
    def test_exports(self):
        self.assertEqual(sorted(ipware.__all__), ["__version__", "get_client_ip"])
        self.assertEqual(ipware.__version__, "9.0.0")

    def test_app_config(self):
        self.assertEqual(apps.get_app_config("ipware").name, "ipware")
