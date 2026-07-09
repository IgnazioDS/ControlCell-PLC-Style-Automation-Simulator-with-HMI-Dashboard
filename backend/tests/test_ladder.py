"""Ladder evaluator semantics and interlock rung behavior."""
from app.sim.ladder import RUNGS, Contact, Rung, evaluate_ladder, evaluate_rung, ladder_as_dict


def make_rung(branches) -> Rung:
    return Rung(number=99, comment="test", branches=branches, coil="OUT")


class TestEvaluator:
    def test_series_contacts_are_anded(self):
        rung = make_rung(((Contact("A"), Contact("B")),))
        assert evaluate_rung(rung, {"A": True, "B": True}) is True
        assert evaluate_rung(rung, {"A": True, "B": False}) is False

    def test_branches_are_ored(self):
        rung = make_rung(((Contact("A"),), (Contact("B"),)))
        assert evaluate_rung(rung, {"A": False, "B": True}) is True
        assert evaluate_rung(rung, {"A": False, "B": False}) is False

    def test_normally_closed_contact_inverts(self):
        rung = make_rung(((Contact("A", negated=True),),))
        assert evaluate_rung(rung, {"A": False}) is True
        assert evaluate_rung(rung, {"A": True}) is False

    def test_missing_tag_reads_false(self):
        rung = make_rung(((Contact("GHOST"),),))
        assert evaluate_rung(rung, {}) is False

    def test_evaluate_ladder_does_not_mutate_input(self):
        tags = {"ESTOP_OK": True, "GUARD_CLOSED": True, "NO_FAULT": True}
        snapshot = dict(tags)
        evaluate_ladder(tags)
        assert tags == snapshot

    def test_later_rungs_see_earlier_coils(self):
        # Rung 2 (MOTOR_RUN) references SAFETY_OK produced by rung 1.
        tags = {
            "ESTOP_OK": True, "GUARD_CLOSED": True, "NO_FAULT": True,
            "MODE_RUNNING": True, "STATION_BUSY": False,
        }
        result = evaluate_ladder(tags)
        assert result["SAFETY_OK"] is True
        assert result["MOTOR_RUN"] is True


class TestInterlocks:
    def base_tags(self, **overrides) -> dict:
        tags = {
            "ESTOP_OK": True, "GUARD_CLOSED": True, "NO_FAULT": True,
            "MODE_RUNNING": True, "MODE_STARTING": False, "MODE_STOPPED": False,
            "MODE_FAULTED": False, "MODE_RESETTING": False,
            "STATION_IDLE": True, "STATION_BUSY": False,
        }
        tags.update(overrides)
        return tags

    def test_estop_kills_motor(self):
        result = evaluate_ladder(self.base_tags(ESTOP_OK=False))
        assert result["MOTOR_RUN"] is False

    def test_guard_open_kills_motor(self):
        result = evaluate_ladder(self.base_tags(GUARD_CLOSED=False))
        assert result["MOTOR_RUN"] is False

    def test_station_busy_pauses_belt(self):
        result = evaluate_ladder(self.base_tags(STATION_BUSY=True))
        assert result["MOTOR_RUN"] is False

    def test_beacon_priority_states(self):
        red = evaluate_ladder(self.base_tags(MODE_FAULTED=True, MODE_RUNNING=False))
        assert red["BEACON_RED"] is True
        green = evaluate_ladder(self.base_tags())
        assert green["BEACON_GREEN"] is True
        amber = evaluate_ladder(self.base_tags(MODE_RUNNING=False, MODE_STOPPED=True))
        assert amber["BEACON_AMBER"] is True


class TestSerialization:
    def test_ladder_as_dict_round_trips_all_rungs(self):
        data = ladder_as_dict()
        assert len(data) == len(RUNGS)
        for rung_dict, rung in zip(data, RUNGS):
            assert rung_dict["coil"] == rung.coil
            assert len(rung_dict["branches"]) == len(rung.branches)
