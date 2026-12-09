"""
Taster: delay-tolerant job runner.
Self-contained. Demonstrates k-of-n placement, a node kill, and resume on the
surviving nodes. Full dual-ledger and production transport are not included.
"""

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Dict

DEMO_NODES = (("node-a", "T0", 1.0), ("node-b", "T1", 5.0), ("node-c", "T2", 30.0))


class TasterRunner:
    """Minimal in-memory placement with persistence."""

    def __init__(self, path: str = "data/state.json"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.nodes: Dict[str, dict] = {}
        self.jobs: Dict[str, dict] = {}
        self._load()

    def _load(self):
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError) as exc:
            # Keep the unreadable file for inspection instead of silently overwriting it.
            corrupt = self.path.with_name(self.path.name + ".corrupt")
            os.replace(self.path, corrupt)
            print(f"warning: {self.path} was unreadable ({exc}); moved to {corrupt}", file=sys.stderr)
            return
        self.nodes = data.get("nodes", {})
        self.jobs = data.get("jobs", {})

    def _save(self):
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(json.dumps({"nodes": self.nodes, "jobs": self.jobs}, indent=2))
        os.replace(tmp, self.path)

    def add_node(self, node_id: str, tier: str = "T0", max_delay_sec: float = 1.0):
        self.nodes[node_id] = {"tier": tier, "max_delay_sec": max_delay_sec, "alive": True}
        self._save()

    def alive_nodes(self):
        return [nid for nid, node in self.nodes.items() if node["alive"]]

    def submit(self, job_name: str, k: int = 2, n: int = 3) -> dict:
        if k < 1 or n < k:
            raise ValueError("need 1 <= k <= n")
        alive = self.alive_nodes()
        if len(alive) < k:
            return {"status": "insufficient_nodes", "placed_on": []}
        placed = alive[:n]
        qid = hashlib.sha256(job_name.encode()).hexdigest()[:16]
        self.jobs[qid] = {"name": job_name, "placed_on": placed, "k": k, "n": n, "status": "running"}
        self._save()
        return {"status": "running", "placed_on": placed, "q_commitment": qid}

    def kill(self, node_id: str) -> dict:
        if node_id in self.nodes:
            self.nodes[node_id]["alive"] = False
        affected = []
        for jid, job in self.jobs.items():
            if node_id in job.get("placed_on", []):
                remaining = [n for n in job["placed_on"] if n != node_id and self.nodes.get(n, {}).get("alive")]
                affected.append({"job": jid, "remaining": remaining, "can_continue": len(remaining) >= job.get("k", 1)})
        self._save()
        return {"affected_jobs": affected}

    def resume(self, q_commitment: str) -> dict:
        """Resume a job on the placed nodes that are still alive (needs at least k)."""
        job = self.jobs.get(q_commitment)
        if job is None:
            return {"status": "not_found"}
        survivors = [n for n in job["placed_on"] if self.nodes.get(n, {}).get("alive")]
        if len(survivors) < job.get("k", 1):
            job["status"] = "stalled"
            self._save()
            return {"status": "stalled", "placed_on": survivors}
        job["placed_on"] = survivors
        job["status"] = "resumed"
        self._save()
        return {"status": "resumed", "placed_on": survivors}

    def node_count(self) -> int:
        return len(self.nodes)


def run_demo(path: str = "data/state.json") -> dict:
    print("=== Sovereign Compute Taster ===")
    runner = TasterRunner(path)
    print(f"Nodes loaded from previous runs: {runner.node_count()}")

    # Every demo run starts with all three demo nodes up, so the demo is repeatable.
    for node_id, tier, delay in DEMO_NODES:
        if node_id not in runner.nodes or not runner.nodes[node_id]["alive"]:
            runner.add_node(node_id, tier=tier, max_delay_sec=delay)
            print(f"Registered {node_id} ({tier})")

    result = runner.submit("demo-job", k=2, n=3)
    print(f"Submitted (k=2, n=3): {result['status']} on {result.get('placed_on')}")

    resume = {"status": "not_run"}
    if result["status"] == "running":
        killed = result["placed_on"][0]
        kill = runner.kill(killed)
        for item in kill["affected_jobs"]:
            print(f"Killed {killed}: job {item['job']} has {len(item['remaining'])} of k=2 nodes left, can continue: {item['can_continue']}")
        resume = runner.resume(result["q_commitment"])
        print(f"Resume: {resume['status']} on {resume.get('placed_on')}")

    print(f"Final nodes: {runner.node_count()}")
    print(f"State saved to {path}")
    print("=== Done (taster — full source under license) ===")
    return resume


if __name__ == "__main__":
    run_demo()
