"""Deterministic reference simulation for balancing data, not a production game engine."""
import argparse
import json
import random
from collections import Counter
from validate_data import load_data, validate_project

REGIONS = ("region_alpha", "region_beta", "region_gamma")
INITIAL = {
    "ai_capability": 25, "ai_adoption": 25, "capital_heat": 45,
    "compute_availability": 55, "energy_supply": 60, "public_trust": 65,
    "social_alertness": 20, "global_governance_progress": 15,
    "regional_regulation": 15, "system_irreversibility": 10,
    "quality_data_supply": 65, "labor_pressure": 20}
REGIONAL_KEYS = {"ai_adoption", "capital_heat", "compute_availability", "energy_supply",
                 "public_trust", "social_alertness", "regional_regulation",
                 "quality_data_supply", "labor_pressure"}

def phase(month):
    return 1 if month <= 24 else 2 if month <= 48 else 3 if month <= 84 else 4

def clamp(n):
    return max(0, min(100, n))

class Simulation:
    def __init__(self, seed, mvp=False, data=None):
        self.data = data or load_data()
        self.rng = random.Random(seed)
        self.seed = seed
        self.month = 0
        self.global_stats = {k: v for k, v in INITIAL.items() if k != "regional_regulation"}
        self.regions = {r: {k: clamp(INITIAL[k] + offset) for k in REGIONAL_KEYS}
                        for r, offset in zip(REGIONS, (-8, 0, 8))}
        self.tech = set()
        self.flags = {}
        self.last = {}
        self.groups = set()
        self.modifiers = []
        self.queue = []
        self.log = []
        self.news = []
        self.history = []
        self.historical = self.data["HistoricalNews"]
        self.news_last = {}
        self.last_major = -1000
        self.last_system_month = 0
        self.events = {e["id"]: e for e in self.data["SystemEvent"]}
        self.chains = {c["id"]: c for c in self.data["EventChain"]}
        self.starts = {c["start_event_id"]: c for c in self.chains.values()}
        self.ambient = self.data["AmbientNews"]
        if mvp:
            m = self.data["MVP"]
            self.events = {k: self.events[k] for k in m["event_ids"]}
            self.chains = {k: self.chains[k] for k in m["chain_ids"]}
            self.starts = {c["start_event_id"]: c for c in self.chains.values()}
            self.ambient = [a for a in self.ambient if a["id"] in m["ambient_ids"]]
            self.historical = [h for h in self.historical if h["id"] in m["historical_ids"]]

    def stat(self, scope, key, region):
        store = self.global_stats if scope == "global" else self.regions[region]
        return clamp(store[key] + sum(m["amount"] for m in self.modifiers
                     if m["scope"] == scope and m["key"] == key
                     and (scope == "global" or m["region"] == region)))

    def condition(self, c, region=None):
        kind = c["kind"]
        if kind == "always": return True
        if kind == "all": return all(self.condition(x, region) for x in c["items"])
        if kind == "any": return any(self.condition(x, region) for x in c["items"])
        if kind == "tech": return c["id"] in self.tech
        if kind == "flag": return self.flags.get(c["id"], False) == c["value"]
        if kind == "occurred": return any(k[0] == c["id"] for k in self.last)
        if kind == "month": value = self.month
        elif kind == "phase": value = phase(self.month)
        elif kind == "stat":
            if c["scope"] == "region" and region is None: return False
            value = self.stat(c["scope"], c["key"], region)
        else: raise ValueError(kind)
        return {"gte": value >= c["value"], "lte": value <= c["value"],
                "eq": value == c["value"], "gt": value > c["value"],
                "lt": value < c["value"]}[c["op"]]

    def weighted(self, values, weight):
        total = sum(weight(v) for v in values)
        roll = self.rng.randrange(total)
        for v in values:
            roll -= weight(v)
            if roll < 0: return v
        raise AssertionError("unreachable")

    def eligible(self, e, region):
        key = (e["id"], region if e["scope"] == "region" else None)
        last = self.last.get(key)
        if last is not None and (not e["repeatable"] or self.month - last < e["cooldown_months"]):
            return False
        if e["exclusive_group"] and e["exclusive_group"] in self.groups: return False
        if e["severity"] == "major" and self.month - self.last_major < 6: return False
        return any(self.condition(o["condition"], region) for o in e["options"])

    def effect(self, fx, region, source):
        kind = fx["kind"]
        if kind == "flag":
            self.flags[fx["id"]] = fx["value"]
        elif kind == "schedule":
            ev = fx["event"]
            self.queue.append({"due": self.month + ev["delay_months"], "event": ev["event_id"],
                               "region": region, "chain": None, "expires": 120})
        elif kind == "modifier":
            self.modifiers.append(dict(fx, region=region, source=source,
                                       expires=self.month + fx["duration_months"]))
        elif kind == "add":
            store = self.global_stats if fx["scope"] == "global" else self.regions[region]
            store[fx["key"]] = clamp(store[fx["key"]] + fx["amount"])
        else: raise ValueError(kind)

    def settle(self, e, region, chain=None, expires=None):
        opts = [o for o in e["options"] if self.condition(o["condition"], region)]
        option = self.weighted(opts, lambda o: o["weight"])
        key = (e["id"], region if e["scope"] == "region" else None)
        self.last[key] = self.month
        if e["exclusive_group"]: self.groups.add(e["exclusive_group"])
        if e["severity"] == "major": self.last_major = self.month
        for fx in option["effects"]: self.effect(fx, region, e["id"])
        self.last_system_month = self.month
        self.log.append({"month": self.month, "event": e["id"], "region": region, "option": option["id"]})
        if chain is None and e["id"] in self.starts:
            chain = self.starts[e["id"]]
            expires = self.month + chain["expiry_months"]
        if chain and e["id"] not in chain["terminal_ids"]:
            for t in chain["transitions"]:
                if t["from"] == e["id"] and self.condition(t["condition"], region):
                    self.queue.append({"due": self.month + t["delay_months"], "event": t["to"],
                                       "region": region, "chain": chain["id"], "expires": expires})
                    break

    def advance_world(self):
        # Illustrative core growth for balancing only.
        for k, delta in {"ai_capability": 0.35, "ai_adoption": 0.4,
                         "capital_heat": 0.12, "compute_availability": -0.08,
                         "energy_supply": -0.05, "social_alertness": 0.12,
                         "global_governance_progress": 0.1,
                         "system_irreversibility": 0.22}.items():
            self.global_stats[k] = clamp(self.global_stats[k] + delta)
        for values in self.regions.values():
            for k, delta in {"ai_adoption": 0.35, "energy_supply": -0.05,
                             "social_alertness": 0.12}.items():
                values[k] = clamp(values[k] + delta)

    def step(self):
        if self.month >= 120: return False
        self.month += 1
        self.advance_world()
        self.modifiers = [m for m in self.modifiers if m["expires"] > self.month]
        self.tech.update(t for t, m in (("tech_open_weights", 30),
                         ("tech_deployment_evaluation", 60)) if self.month >= m)
        self.queue = [q for q in self.queue if q["expires"] >= self.month]
        self.queue.sort(key=lambda q: (q["due"], q["event"], q["region"] or ""))
        settled = False
        for q in list(self.queue):
            if q["due"] > self.month: continue
            e = self.events.get(q["event"])
            if not e:
                self.queue.remove(q)
                continue
            region = q["region"] if e["scope"] == "region" else None
            if e["scope"] == "region" and region is None:
                self.queue.remove(q)
                continue
            if self.eligible(e, region):
                self.queue.remove(q)
                self.settle(e, region, self.chains.get(q["chain"]), q["expires"])
                settled = True
                break
            # An already completed one-time event or closed group cannot become eligible.
            key = (e["id"], region if e["scope"] == "region" else None)
            if (key in self.last and not e["repeatable"]) or e["exclusive_group"] in self.groups:
                self.queue.remove(q)
        if not settled and (self.month - self.last_system_month >= 8 or self.rng.randrange(100) < (12, 16, 20, 20)[phase(self.month)-1]):
            candidates = []
            for e in sorted(self.events.values(), key=lambda x: x["id"]):
                if e["activation"] != "pool": continue
                for region in (REGIONS if e["scope"] == "region" else (None,)):
                    if (phase(self.month) in e["phases"] and self.eligible(e, region)
                            and self.condition(e["condition"], region)
                            and (self.month - self.last_system_month >= 8 or self.rng.randrange(100) < e["chance_percent"])):
                        candidates.append((e, region))
            if candidates:
                e, region = self.weighted(candidates, lambda pair: pair[0]["weight"])
                self.settle(e, region)
        if self.month % (3 if phase(self.month) == 1 else 2) == 0:
            choices = [a for a in self.ambient if phase(self.month) in a["phases"]
                       and self.month - self.news_last.get(a["id"], -1000) >= a["cooldown_months"]
                       and self.condition(a["condition"])]
            if choices:
                if self.month % 12 == 0:
                    historical = [h for h in self.historical if phase(self.month) in h["display_phases"]
                                  and self.month - self.news_last.get(h["id"], -1000) >= 24]
                    if historical:
                        h = self.weighted(historical, lambda x: 1)
                        self.news_last[h["id"]] = self.month
                        self.history.append({"month": self.month, "id": h["id"]})
                    else:
                        historical = []
                else:
                    historical = []
                if not historical:
                    a = self.weighted(choices, lambda x: x["weight"])
                    self.news_last[a["id"]] = self.month
                    self.news.append({"month": self.month, "id": a["id"]})
        if self.month == 120:
            self.queue.clear()
        return True

    def run(self, months=120):
        for _ in range(months):
            if not self.step(): break
        return {"seed": self.seed, "months": self.month, "events": self.log, "news": self.news, "history": self.history,
                "global_stats": self.global_stats, "regions": self.regions,
                "pending": self.queue, "flags": self.flags,
                "counts": dict(sorted(Counter(e["event"] for e in self.log).items()))}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--months", type=int, default=120, choices=range(1, 121), metavar="1..120")
    parser.add_argument("--mvp", action="store_true")
    args = parser.parse_args()
    validate_project()
    print(json.dumps(Simulation(args.seed, args.mvp).run(args.months), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
