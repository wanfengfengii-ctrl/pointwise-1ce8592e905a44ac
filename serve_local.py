import argparse
import signal
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from display.local_console import serve_console
from rounds.local_office import OfficeHandler, serve_office


class ReadyOffice(OfficeHandler):
    def do_GET(self):
        if self.path == "/healthz":
            self.reply(200, {"status": "ready"})
        else:
            self.reply(404, {"status": "error", "code": "unknown_route"})


def serve(data_dir, port):
    with serve_console(data_dir / "console.sqlite3") as console:
        url = f"http://127.0.0.1:{console.server_port}"
        with serve_office(data_dir / "office.sqlite3", url, port) as office:
            office.RequestHandlerClass = ReadyOffice
            worker = Thread(target=console.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
            worker.start()
            try:
                office.serve_forever(poll_interval=0.1)
            finally:
                console.shutdown()
                worker.join()


def main(argv=None):
    parser = argparse.ArgumentParser(description="启动青禾课堂办公端和现场端")
    parser.add_argument("--host", choices=("127.0.0.1",), default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8011)
    parser.add_argument("--data-dir", type=Path)
    args = parser.parse_args(argv)
    with ExitStack() as stack:
        data_dir = args.data_dir
        if data_dir is None:
            data_dir = Path(stack.enter_context(TemporaryDirectory(prefix="qinghe-api-")))
        else:
            data_dir.mkdir(parents=True, exist_ok=True)
        serve(data_dir, args.port)


def exit_on_term(signum, frame):
    raise SystemExit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, exit_on_term)
    try:
        main()
    except KeyboardInterrupt:
        pass
