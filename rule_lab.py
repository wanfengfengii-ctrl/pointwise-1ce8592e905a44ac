from http.client import RemoteDisconnected
from threading import Event, Lock
from urllib.error import URLError

from display.local_console import serve_console
from http_json import encode_json
from tests.support import ROUND, Lab, ObservedConsole, sample, sample_ids


class ReplyDroppingConsole(ObservedConsole):
    def reply(self, status, result):
        if self.server.lab.take_reply(self.path, status, result):
            self.close_connection = True
            return
        super().reply(status, result)


class RuleLab(Lab):
    def __init__(self):
        super().__init__()
        self._reply_lock = Lock()
        self._next_drop = None

    def start_console(self):
        server = serve_console(self.console_path, self.console_port, handler_class=ReplyDroppingConsole)
        server.lab = self
        self.console_port = server.server_port
        self.console_worker = self.run(server)
        self.console_server = server

    def drop_next_reply(self, route, **fields):
        dropped = Event()
        with self._reply_lock:
            if self._next_drop is not None:
                raise RuntimeError("a reply drop is already armed")
            self._next_drop = (route, fields, dropped)
        return dropped

    def take_reply(self, route, status, result):
        with self._reply_lock:
            if status != 200 or self._next_drop is None:
                return False
            target, fields, dropped = self._next_drop
            if route != target or any(key not in result or result[key] != value for key, value in fields.items()):
                return False
            self._next_drop = None
            dropped.set()
            return True


def prepare_vouchers(lab):
    lesson_input = sample("lesson.json")
    lesson_input["examples"].append({"sample_id": "Y", "name": "反查小输入", "text": "把三格的结果逐格抄到纸上。"})
    lesson = lab.office("/publish", **lesson_input)
    lab.office("/open", round_id=ROUND, lesson_id=lesson["lesson_id"], participants=[
        {"learner_id": "lin", "consoles": ["east", "west"]},
        {"learner_id": "mei", "consoles": ["annex"]},
    ])
    east = lab.issue("east-old", "A", "X", console_id="east")
    west = lab.issue("west-old", "B", "Y", console_id="west")
    check(("installed", "installed"), (east.get("delivery"), west.get("delivery")))
    return lesson, east["grant"], west["grant"]


def check(expected, actual):
    if actual != expected:
        raise AssertionError({"expected": expected, "actual": actual})


def main():
    with RuleLab() as lab:
        prepare_vouchers(lab)
        dropped = lab.drop_next_reply("/present", status="displayed", grant_id="east-old")
        try:
            lab.present("east-old", "A")
        except RemoteDisconnected:
            pass
        except URLError as exc:
            if not isinstance(exc.reason, RemoteDisconnected):
                raise
        else:
            raise AssertionError("the first display reply reached the caller")
        check(True, dropped.is_set())
        east = lab.console("/lookup", round_id=ROUND, grant_id="east-old")
        pending = lab.issue("test-c", "C")["status"]
        check("pending", pending)
        lab.stop_office()
        lab.restart_console()
        check(east, lab.present("east-old", "A"))
        west = lab.present("west-old", "B", console_id="west")
        lab.start_office()
        check(east, lab.reconcile("east-old"))
        check(west, lab.reconcile("west-old"))
        denied = lab.issue("test-c", "C")["status"]
        check("denied", denied)
        record = lab.seal("fixture-close")
        check("sealed", record["status"])
        check([east, west], record["entries"])
        check([1, 2], [entry["receipt"]["sequence"] for entry in record["entries"]])
        displayed = sample_ids(record["entries"])
        check(["A", "B"], displayed)
        print(encode_json({"displayed": displayed, "C_before_reconcile": pending,
                           "C_after_reconcile": denied, "record_id": record["record_id"]}))


if __name__ == "__main__":
    main()
