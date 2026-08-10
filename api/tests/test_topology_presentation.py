"""Presentation semantics for the SIMULATED logical process schematic."""

from __future__ import annotations

from psycopg_pool import ConnectionPool

from app.topology import load_topology


def test_topology_exposes_complete_process_node_semantics(pool: ConnectionPool) -> None:
    topology = load_topology(pool)
    nodes = {node.node: node for node in topology.nodes}

    assert nodes["intake"].kind == "intake"
    assert "Intake" in nodes["intake"].label
    assert nodes["tank"].kind == "tank"
    assert "Tank" in nodes["tank"].label
    assert nodes["n1"].kind == "service-zone"
    assert "Service zone 1" in nodes["n1"].label
    assert nodes["n2"].kind == "service-zone"
    assert "Service zone 2" in nodes["n2"].label


def test_p2_is_the_horizontal_incident_focal_point(pool: ConnectionPool) -> None:
    topology = load_topology(pool)
    p2 = next(device for device in topology.devices if device.asset_id == "P-2")

    assert p2.x == 500.0
    assert p2.y == 200.0
