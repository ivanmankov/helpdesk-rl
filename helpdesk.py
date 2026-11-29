"""Synthetic help desk. Time is measured in five-minute ticks."""

import math
import random
from collections import deque
from dataclasses import dataclass

URGENT, ROUTINE = range(2)
QUEUES = (URGENT, ROUTINE)
TICK_MINUTES = 5
SHIFT = 96
DECISION = 6
SWITCH_TIME = 2
SLA = (12, 24)
MIN_SERVICE = (2, 3)
MAX_SERVICE = (6, 7)
BASE_ARRIVAL = (1.65, 1.70)
BUSY_ARRIVAL = {"regular": (2.45, 2.20), "peak": (3.30, 2.65)}
BUSY_DURATION = {"regular": 18, "peak": 24}
BREACH_COST = (3.0, 1.0)
WAIT_COST = 0.03
SWITCH_COST = 0.10
BACKLOG_COST = 0.75


@dataclass(frozen=True, slots=True)
class Demand:
    queue: int
    arrival: int
    service: int


@dataclass(slots=True)
class Ticket:
    demand: Demand
    started: int | None = None
    completed: int | None = None
    breached: bool = False

    @property
    def deadline(self):
        return self.demand.arrival + SLA[self.demand.queue]


@dataclass(slots=True)
class Worker:
    ticket: Ticket | None = None
    remaining: int = 0

    def tick(self, now):
        if self.ticket is None:
            return
        self.remaining -= 1
        if self.remaining == 0:
            self.ticket.completed = now + 1
            self.ticket = None


def poisson(rng, rate):
    cutoff = math.exp(-rate)
    count = 0
    product = rng.random()
    while product > cutoff:
        product *= rng.random()
        count += 1
    return count


def generate_shift(rng, kind):
    """Generate all service requirements before a controller sees the shift."""
    busy_start = rng.randint(24, 54)
    busy_end = busy_start + BUSY_DURATION[kind]
    arrivals = []
    for tick in range(SHIFT):
        rate = BUSY_ARRIVAL[kind] if busy_start <= tick < busy_end else BASE_ARRIVAL
        for queue in QUEUES:
            for _ in range(poisson(rng, rate[queue] / DECISION)):
                arrivals.append(
                    Demand(queue, tick, rng.randint(MIN_SERVICE[queue], MAX_SERVICE[queue]))
                )
    return tuple(arrivals)


def size_bin(size):
    return sum(size >= boundary for boundary in (1, 3, 6))


def age_bin(age, sla):
    if age is None:
        return 0
    return 1 + int(age * 2 >= sla) + int(age >= sla)


class Desk:
    def __init__(self, demands):
        self.clock = 0
        self.home = ROUTINE
        self.target = None
        self.switch_left = 0
        self.switches = 0
        self.transfer_ticks = 0
        self.wait_ticks = 0
        self.cost = 0.0
        self.queues = [deque(), deque()]
        self.workers = [Worker(), Worker()]
        self.flex = Worker()
        self.tickets = [Ticket(demand) for demand in demands]
        self.arrivals = [[] for _ in range(SHIFT)]
        self.deadlines = [[] for _ in range(SHIFT + 1)]
        for ticket in self.tickets:
            self.arrivals[ticket.demand.arrival].append(ticket)
            if ticket.deadline <= SHIFT:
                self.deadlines[ticket.deadline].append(ticket)
        self.admit()

    def admit(self):
        for ticket in self.arrivals[self.clock]:
            self.queues[ticket.demand.queue].append(ticket)

    def state(self):
        status = "idle"
        if self.switch_left:
            status = "switching"
        elif self.target is not None:
            status = "committed"
        elif self.flex.ticket is not None:
            status = "busy"
        state = []
        for queue, waiting in enumerate(self.queues):
            age = self.clock - waiting[0].demand.arrival if waiting else None
            state.extend((size_bin(len(waiting)), age_bin(age, SLA[queue])))
        return (*state, self.home, status, self.clock // 24)

    def assign(self, worker, queue):
        if worker.ticket is None and self.queues[queue]:
            worker.ticket = self.queues[queue].popleft()
            worker.ticket.started = self.clock
            worker.remaining = worker.ticket.demand.service

    def advance_tick(self):
        for queue in QUEUES:
            self.assign(self.workers[queue], queue)
        if self.target is not None and self.flex.ticket is None and not self.switch_left:
            self.switch_left = SWITCH_TIME
            self.switches += 1
        if self.switch_left:
            self.transfer_ticks += 1
            self.switch_left -= 1
            self.cost += SWITCH_COST
            if self.switch_left == 0:
                self.home = self.target
                self.target = None
        else:
            if self.target is None:
                self.assign(self.flex, self.home)
            self.flex.tick(self.clock)
        for worker in self.workers:
            worker.tick(self.clock)
        waiting = sum(map(len, self.queues))
        self.wait_ticks += waiting
        self.cost += WAIT_COST * waiting
        self.clock += 1
        for ticket in self.deadlines[self.clock]:
            if ticket.completed is None:
                ticket.breached = True
                self.cost += BREACH_COST[ticket.demand.queue]
        if self.clock < SHIFT:
            self.admit()
        else:
            self.cost += BACKLOG_COST * sum(ticket.completed is None for ticket in self.tickets)

    def step(self, target):
        if self.clock >= SHIFT:
            raise RuntimeError("The shift is over")
        if target not in QUEUES:
            raise ValueError("Unknown target queue")
        if self.target is None and target != self.home:
            self.target = target
        before = self.cost
        for _ in range(DECISION):
            self.advance_tick()
        return before - self.cost

    def metrics(self):
        if self.clock != SHIFT:
            raise RuntimeError("Metrics require a completed shift")
        result = {
            "cost": self.cost,
            "transfers": self.switches,
            "transfer_minutes": self.transfer_ticks * TICK_MINUTES,
        }
        for prefix, queue in (("urgent", URGENT), ("routine", ROUTINE)):
            tickets = [ticket for ticket in self.tickets if ticket.demand.queue == queue]
            result.update({
                f"{prefix}_arrived": len(tickets),
                f"{prefix}_eligible": sum(ticket.deadline <= SHIFT for ticket in tickets),
                f"{prefix}_breached": sum(ticket.breached for ticket in tickets),
                f"{prefix}_open": sum(ticket.completed is None for ticket in tickets),
                f"{prefix}_wait_minutes": TICK_MINUTES * sum(
                    (ticket.started if ticket.started is not None else SHIFT)
                    - ticket.demand.arrival for ticket in tickets
                ),
            })
        return result
