import numpy as np
import pytest


def test_public_api_is_intentional_and_small():
    import mixsim
    required = {
        "VehicleClass", "Network", "Demand", "CTMSimulator",
        "FixedSignalController", "DemandProportionalFixedTimeController",
        "HeterogeneousMaxPressureController", "MovementCompositionSaturationController",
        "build_single_intersection", "build_two_intersection_tutorial", "build_grid_4x4",
    }
    assert required.issubset(set(mixsim.__all__))
    for obsolete in [
        "GreenWaveSignalController", "WebsterSignalController",
        "CAVAwareGreedyController", "MPCMaxPressureController",
        "ClosedFormLocalMPCController", "QMaxSaturationController",
    ]:
        assert not hasattr(mixsim, obsolete)


def test_vehicle_class_time_gap_name():
    from mixsim import VehicleClass
    v = VehicleClass("CAV", time_gap_s=0.9, vehicle_length_m=5.0)
    assert v.time_gap_s == 0.9
    with pytest.raises(ValueError):
        VehicleClass("bad", time_gap_s=0.0)


def test_manuscript_grid_shape():
    from mixsim import build_grid_4x4
    net = build_grid_4x4(include_turn_movements=True)
    assert len(net.nodes) == 32
    assert len(net.links) == 40
    assert len(net.movements) == 64
    signalized = [n for n in net.nodes.values() if str(n.node_type.value).lower() == "signalized"]
    assert len(signalized) == 16


def test_default_jam_density_and_cfl_guard():
    from mixsim import CTMSimulator, Demand, VehicleClass, build_single_intersection
    net = build_single_intersection()
    demand = Demand()
    demand.add_od_profile(
        origin_link=1, destination_node="D3", class_name="HDV",
        profile=Demand.constant_profile(0.0), assignment="fixed_shortest", network=net,
    )
    vehicles = [VehicleClass("HDV", 3.0, 5.0), VehicleClass("CAV", 0.9, 5.0)]
    sim = CTMSimulator(net, vehicles, demand, demand, dt=5.0)
    assert abs(sim.net.cell_jam_density_vpm[0] - 0.2) < 1e-12

    demand2 = Demand()
    demand2.add_od_profile(
        origin_link=1, destination_node="D3", class_name="HDV",
        profile=Demand.constant_profile(0.0), assignment="fixed_shortest", network=net,
    )
    with pytest.raises(ValueError, match="CFL condition violated"):
        CTMSimulator(
            net,
            [VehicleClass("HDV", 3.0, 5.0), VehicleClass("CAV", 0.1, 5.0)],
            demand2, demand2, dt=5.0,
        )


def test_composition_dependent_fd_parameters_match_model_equations():
    from mixsim import CTMSimulator, Demand, VehicleClass, build_single_intersection
    net = build_single_intersection()
    demand = Demand()
    demand.add_od_profile(
        origin_link=1, destination_node="D3", class_name="HDV",
        profile=Demand.constant_profile(0.0), assignment="fixed_shortest", network=net,
    )
    vehicles = [
        VehicleClass("HDV", 3.0, 5.0, reference_share=0.5),
        VehicleClass("CAV", 0.9, 5.0, reference_share=0.5),
    ]
    sim = CTMSimulator(net, vehicles, demand, demand, dt=5.0, empty_cell_composition="reference")
    tau_bar = 0.5*3.0 + 0.5*0.9
    vf = 8.33
    expected_qmax = vf / (vf*tau_bar + 5.0)
    expected_w = 5.0 / tau_bar
    qmax, w = sim.effective_parameters()
    assert np.isclose(qmax[0], expected_qmax)
    assert np.isclose(w[0], expected_w)


def test_empty_cell_uses_largest_capacity_by_default():
    from mixsim import CTMSimulator, Demand, VehicleClass, build_single_intersection
    net = build_single_intersection()
    demand = Demand()
    demand.add_od_profile(
        origin_link=1, destination_node="D3", class_name="HDV",
        profile=Demand.constant_profile(0.0), assignment="fixed_shortest", network=net,
    )
    vf = 8.33
    for tau_cav in (0.9, 3.6):
        vehicles = [
            VehicleClass("HDV", 3.0, 5.0, reference_share=0.5),
            VehicleClass("CAV", tau_cav, 5.0, reference_share=0.5),
        ]
        sim = CTMSimulator(net, vehicles, demand, demand, dt=5.0)
        qmax, _ = sim.effective_parameters()
        tau_min = min(3.0, tau_cav)
        assert np.allclose(qmax, vf / (vf * tau_min + 5.0))


def test_cyclic_max_pressure_greens_fill_cycle():
    from mixsim import CTMSimulator, CyclicMaxPressureController, Demand, VehicleClass, build_single_intersection
    net = build_single_intersection()
    demand = Demand(seed=1)
    for o, d in ((1, "D3"), (2, "D4")):
        demand.add_od_profile(
            origin_link=o, destination_node=d, class_name="HDV",
            profile=Demand.constant_profile(600.0 if o == 1 else 200.0),
            assignment="fixed_shortest", network=net,
        )
    ctl = CyclicMaxPressureController(cycle_s=60.0, eta=0.02, lost_time_s=5.0)
    sim = CTMSimulator(net, [VehicleClass("HDV", 3.0, 5.0)], demand, demand,
                       signal_controller=ctl, dt=5.0, capture_routing_history=False)
    sim.run(120)
    assert ctl.greens_log
    for _, _, greens in ctl.greens_log:
        assert np.isclose(sum(greens), 60.0 - 5.0 * len(greens), atol=0.05)
    # the busier approach receives more green once queues have formed
    assert ctl.greens_log[-1][2][0] > ctl.greens_log[-1][2][1]


def test_cyclic_max_pressure_min_green():
    from mixsim import CyclicMaxPressureController
    ctl = CyclicMaxPressureController(cycle_s=120.0, lost_time_s=5.0, min_green_s=10.0)
    shares = np.array([0.97, 0.03])
    g = ctl.split_green(110.0, shares)
    assert np.isclose(g.sum(), 110.0) and np.isclose(g.min(), 10.0) and np.isclose(g[0], 100.0)
    # inactive constraint: identical to the unconstrained softmax split
    shares = np.array([0.4, 0.35, 0.25])
    assert np.allclose(ctl.split_green(100.0, shares), 100.0 * shares)
    assert np.allclose(CyclicMaxPressureController().split_green(100.0, np.array([0.99, 0.01])), [99.0, 1.0])
    # several phases below the minimum
    g = ctl.split_green(100.0, np.array([0.91, 0.05, 0.04]))
    assert np.allclose(g, [80.0, 10.0, 10.0])
    with pytest.raises(ValueError):
        ctl.split_green(25.0, np.array([0.5, 0.5, 0.0]))


def test_demand_units_and_conservative_small_run():
    from mixsim import CTMSimulator, Demand, FixedSignalController, MovementCompositionSaturationController, VehicleClass, build_single_intersection
    net = build_single_intersection()
    demand = Demand(seed=1)
    demand.add_od_profile(
        origin_link=1, destination_node="D3", class_name="HDV",
        profile=Demand.constant_profile(360.0), assignment="fixed_shortest", network=net,
    )
    demand.add_od_profile(
        origin_link=2, destination_node="D4", class_name="CAV",
        profile=Demand.constant_profile(360.0), assignment="fixed_shortest", network=net,
    )
    sim = CTMSimulator(
        net,
        [VehicleClass("HDV", 3.0, 5.0), VehicleClass("CAV", 0.9, 5.0)],
        demand, demand,
        FixedSignalController(), MovementCompositionSaturationController(), dt=5.0,
    )
    hist = sim.run(24)
    assert len(hist.time_s) >= 24
    assert max(abs(x) for x in hist.residual) < 1e-8


def test_ring_radial_city_network_and_short_run():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
    from mixsim.scenarios import build_ring_radial_city
    from ring_radial_city import build_city_simulation

    net = build_ring_radial_city()
    assert len(net.links) == 56
    assert sum(len(n.phases) for n in net.nodes.values()) == 24
    sim = build_city_simulation(0.5, "mp")
    sim.run(60)
    assert float(sim.x.sum()) > 0.0


def test_lanes_scale_storage():
    from mixsim.network import Network
    from mixsim.node_type import NodeType
    net = Network()
    a = net.add_node(NodeType.ORIGIN, 0.0, 0.0, node_name="A")
    b = net.add_node(NodeType.DESTINATION, 100.0, 0.0, node_name="B")
    l1 = net.add_link("A", "B", 100.0, 2, jam_density_vpm=0.2, lanes=1.0)
    l2 = net.add_link("A", "B", 100.0, 2, jam_density_vpm=0.2, lanes=3.0)
    c = net.compile(dt=1.0)
    s1 = c.cell_storage_veh[c.link_cells[l1.link_id]]
    s2 = c.cell_storage_veh[c.link_cells[l2.link_id]]
    assert np.allclose(s1, 10.0) and np.allclose(s2, 30.0)
    with pytest.raises(ValueError):
        net.add_link("A", "B", 100.0, 2, lanes=0.0)


def _city_sim(history):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
    from ring_radial_city import build_city_simulation
    sim = build_city_simulation(0.5, "mp")
    sim.history_mode = history
    return sim


def test_light_history_gives_the_same_trajectory():
    full, light = _city_sim("full"), _city_sim("light")
    hf, hl = full.run(90), light.run(90)
    assert len(hf.time_s) == len(hl.time_s)
    for a, b in zip(hf.cell_state, hl.cell_state):
        assert np.allclose(a, b, atol=1e-10)
    assert np.allclose(hf.virtual_queue_total, hl.virtual_queue_total, atol=1e-10)


def test_routes_only_use_existing_movements():
    sim = _city_sim("light")
    sim.run(20)
    net = sim.raw_network
    allowed = {}
    for m in net.movements.values():
        allowed.setdefault(m.from_link, set()).add(m.to_link)
    for (lid, _), routes in sim.demand.current_routes_by_commodity.items():
        used = {k for k, v in routes.items() if v > 0}
        assert used <= allowed.get(lid, set())


def test_berlin_city_models_build():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cities"))
    import scenarios as S
    m = S.city_model("friedrichshain")
    assert m.stats["zones"] == 23 and m.stats["signalized"] > 20
    net = m.network
    has_mv = {mv.from_link for mv in net.movements.values()}
    has_out = {link.from_node for link in net.links.values()}
    for lid, link in net.links.items():
        if link.to_node in has_out:
            assert lid in has_mv, "a link that ends at a node with exits needs a movement (dead ends too)"
    vol = np.array([v for _, _, v in m.od])
    for case in ("west", "inner", "long"):
        s = S.het_share_fn(case, m, 0.5)
        assert abs(float((s * vol).sum() / vol.sum()) - 0.5) < 1e-9
