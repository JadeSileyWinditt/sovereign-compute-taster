import random

from runner import TasterRunner, run_demo
from transport import LoopbackTransport


def test_demo_is_repeatable(tmp_path):
    path = str(tmp_path / "state.json")
    for _ in range(4):
        assert run_demo(path)["status"] == "resumed"


def test_kill_respects_k(tmp_path):
    r = TasterRunner(str(tmp_path / "s.json"))
    r.add_node("a")
    r.add_node("b")
    res = r.submit("job", k=2, n=2)
    kill = r.kill("a")
    assert kill["affected_jobs"][0]["can_continue"] is False
    assert r.resume(res["q_commitment"])["status"] == "stalled"


def test_resume_drops_dead_nodes(tmp_path):
    r = TasterRunner(str(tmp_path / "s.json"))
    for n in ("a", "b", "c"):
        r.add_node(n)
    res = r.submit("job", k=2, n=3)
    r.kill("a")
    out = r.resume(res["q_commitment"])
    assert out["status"] == "resumed"
    assert out["placed_on"] == ["b", "c"]


class FakeClock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


def test_resume_after_delay_across_restart(tmp_path):
    path = str(tmp_path / "s.json")
    clock = FakeClock()
    r = TasterRunner(path, clock=clock)
    for n in ("a", "b", "c"):
        r.add_node(n)
    q = r.submit("job", k=2, n=3)["q_commitment"]
    r.kill("a")
    clock.t += 45 * 60                       # 45 minutes later, after a restart
    out = TasterRunner(path, clock=clock).resume(q, max_delay_sec=3600)
    assert out["status"] == "resumed"
    assert out["placed_on"] == ["b", "c"]
    assert out["delay_sec"] == 45 * 60


def test_resume_refused_outside_allowed_delay(tmp_path):
    path = str(tmp_path / "s.json")
    clock = FakeClock()
    r = TasterRunner(path, clock=clock)
    for n in ("a", "b", "c"):
        r.add_node(n)
    q = r.submit("job", k=2, n=3)["q_commitment"]
    clock.t += 3600.001
    out = r.resume(q, max_delay_sec=3600)
    assert out["status"] == "failed"
    assert TasterRunner(path, clock=clock).jobs[q]["status"] == "expired"
    clock.t -= 7200                          # clock moved before the submission
    assert r.resume(q)["status"] == "failed"


def test_state_survives_restart(tmp_path):
    path = str(tmp_path / "s.json")
    r = TasterRunner(path)
    r.add_node("a")
    assert TasterRunner(path).node_count() == 1


def test_corrupt_state_is_kept_aside(tmp_path):
    path = tmp_path / "s.json"
    path.write_text("{not json")
    r = TasterRunner(str(path))
    assert r.node_count() == 0
    assert (tmp_path / "s.json.corrupt").exists()


def test_loopback_seeded_drops():
    random.seed(7)
    t = LoopbackTransport(port=0, drop_rate=0.5)
    delivered = sum(1 for i in range(10) if t.send({"i": i}))
    received = sum(1 for _ in range(delivered) if t.recv(0.2))
    t.close()
    assert 0 < delivered < 10
    assert received == delivered

