"""Run the established offline unittest suite without manual provider probes."""
from pathlib import Path
import argparse
import os
import sys
import unittest
import socket
from contextvars import ContextVar

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {'test_cloud', 'test_ost_login', 'test_reddit', 'test_sentiment', 'test_llm_sentiment'}


def test_modules(focused=False):
    return [p.stem for p in sorted(ROOT.glob('test_*.py'))
            if p.stem not in EXCLUDED and (not focused or p.stem.startswith('test_hr11_') or p.stem == 'test_dev_environment')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--focused', action='store_true')
    args = parser.parse_args()
    os.chdir(ROOT)
    os.environ['PYTHON_DOTENV_DISABLED'] = '1'
    os.environ['TRADING_OFFLINE_TESTS'] = '1'
    # The host can inject Git command-line config into this process. Some tests
    # launch Git with intentionally narrow environments, leaving COUNT set but
    # its VALUE entries absent. The offline suite must use its own clean Git env.
    for name in tuple(os.environ):
        if name.startswith('GIT_CONFIG_'):
            del os.environ[name]
    # Test imports must not probe broker, LLM or market services.
    def offline(*args, **kwargs):
        raise OSError('external sockets disabled by safe test runner')
    # CPython on Windows implements socketpair with an internal loopback
    # connection. Asyncio needs that pair even for wholly mocked transports.
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    original_bind = socket.socket.bind
    original_close = socket.socket.close
    original_create_connection = socket.create_connection
    original_socketpair = socket.socketpair
    building_pair = ContextVar('building_offline_socketpair', default=False)
    fixture_ports = {}

    def is_fixture(address):
        return (isinstance(address, tuple) and len(address) >= 2
                and address[0] in ('127.0.0.1', '::1')
                and address[1] in fixture_ports.values())

    def bind(sock, address):
        result = original_bind(sock, address)
        if (isinstance(address, tuple) and len(address) >= 2
                and address[0] in ('127.0.0.1', '::1') and address[1] == 0):
            fixture_ports[id(sock)] = sock.getsockname()[1]
        return result

    def close(sock):
        fixture_ports.pop(id(sock), None)
        return original_close(sock)

    def connect(sock, address):
        if ((building_pair.get() and isinstance(address, tuple)
             and address[0] in ('127.0.0.1', '::1')) or is_fixture(address)):
            return original_connect(sock, address)
        return offline()

    def connect_ex(sock, address):
        if is_fixture(address):
            return original_connect_ex(sock, address)
        return offline()

    def create_connection(address, *args, **kwargs):
        if is_fixture(address):
            return original_create_connection(address, *args, **kwargs)
        return offline()

    def socketpair(*args, **kwargs):
        token = building_pair.set(True)
        try:
            return original_socketpair(*args, **kwargs)
        finally:
            building_pair.reset(token)

    socket.socket.bind = bind
    socket.socket.close = close
    socket.socket.connect = connect
    socket.socketpair = socketpair
    socket.socket.connect_ex = connect_ex
    socket.create_connection = create_connection
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT))
    suite = unittest.defaultTestLoader.loadTestsFromNames(test_modules(args.focused))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
