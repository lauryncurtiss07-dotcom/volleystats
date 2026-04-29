"""Stat calculation engine and match state lifecycle management."""

from collections.abc import Callable, Iterable, Iterator
from dataclasses import fields
from datetime import datetime, timezone
import logging
from typing import Any
from uuid import uuid4

from volleyball_app.exceptions import InvalidStatError, PlayerNotFoundError
from volleyball_app.models import MatchStats, Player, PlayerSetStats, StatLine
from volleyball_app.validators import log_action


class StatsEngine:
    """Own in-memory match state and provide volleyball stat calculations."""

    def __init__(self) -> None:
        """Initialize empty match state containers.

        Args:
            None.

        Returns:
            None.
        """
        self._matches: dict[str, dict[str, MatchStats]] = {}
        self._current_set_number: dict[str, int] = {}
        self._action_history: dict[str, list[dict]] = {}
        self._match_status: dict[str, str] = {}
        self._logger = logging.getLogger(__name__)

    def iter_stats_rows(
        self, players: Iterable[Player]
    ) -> Iterator[tuple[int, str, int, int]]:
        """Yield rank rows for roster score display.

        Args:
            players: Iterable of player objects.

        Returns:
            Iterator of rank, name, number, and score tuples.
        """
        for index, player in enumerate(players, start=1):
            yield (index, player.name, player.number, player.score)

    def total_attack_attempts(self, stats: StatLine) -> int:
        """Compute total attack attempts from attack-related counters."""
        return stats.kills + stats.attack_errors + stats.attacks

    def hitting_efficiency(self, stats: StatLine) -> float | None:
        """Calculate hitting efficiency for a stat line."""
        total = self.total_attack_attempts(stats)
        if total == 0:
            return None
        return (stats.kills - stats.attack_errors) / total

    def kill_percentage(self, stats: StatLine) -> float | None:
        """Calculate kill percentage from total attack attempts."""
        total = self.total_attack_attempts(stats)
        if total == 0:
            return None
        return stats.kills / total

    def total_serve_attempts(self, stats: StatLine) -> int:
        """Compute total serve attempts from serving counters."""
        return stats.aces + stats.serve_errors + stats.serve_attempts

    def ace_percentage(self, stats: StatLine) -> float | None:
        """Calculate ace percentage for a stat line."""
        total = self.total_serve_attempts(stats)
        if total == 0:
            return None
        return stats.aces / total

    def serve_error_percentage(self, stats: StatLine) -> float | None:
        """Calculate serve error percentage for a stat line."""
        total = self.total_serve_attempts(stats)
        if total == 0:
            return None
        return stats.serve_errors / total

    def total_block_attempts(self, stats: StatLine) -> int:
        """Compute total block attempts from defense counters."""
        return stats.solo_blocks + stats.assist_blocks + stats.block_errors

    def block_efficiency(self, stats: StatLine) -> float | None:
        """Calculate block efficiency percentage for a stat line."""
        total = self.total_block_attempts(stats)
        if total == 0:
            return None
        block_kills = stats.solo_blocks + (stats.assist_blocks * 0.5)
        return ((block_kills - stats.block_errors) / total) * 100

    def _iter_set_stats(self, match: MatchStats) -> Iterator[StatLine]:
        """Yield each set stat line from one match record."""
        for player_set in match.sets:
            yield player_set.stats

    def kills_per_set(self, match: MatchStats) -> float:
        """Average kills per set."""
        return self._average_for_set_stat(match, "kills")

    def assists_per_set(self, match: MatchStats) -> float:
        """Average assists per set."""
        return self._average_for_set_stat(match, "assists")

    def blocks_per_set(self, match: MatchStats) -> float:
        """Average weighted blocks per set."""
        sets = list(self._iter_set_stats(match))
        if not sets:
            return 0.0
        total = sum(
            line.solo_blocks + (line.assist_blocks * 0.5)
            for line in sets
        )
        return total / len(sets)

    def aces_per_set(self, match: MatchStats) -> float:
        """Average aces per set."""
        return self._average_for_set_stat(match, "aces")

    def digs_per_set(self, match: MatchStats) -> float:
        """Average digs per set."""
        return self._average_for_set_stat(match, "digs")

    def passing_average(self, stats: StatLine) -> float:
        """Calculate weighted passing average."""
        total_passes = stats.pass_3 + stats.pass_2 + stats.pass_1 + stats.pass_0
        if total_passes == 0:
            return 0.0
        weighted_total = (3 * stats.pass_3) + (2 * stats.pass_2) + stats.pass_1
        return weighted_total / total_passes

    def passing_average_by_set(self, match: MatchStats) -> list[tuple[int, float]]:
        """Calculate passing averages for each set number."""
        rows: list[tuple[int, float]] = []
        for player_set in match.sets:
            rows.append(
                (player_set.set_number, self.passing_average(player_set.stats))
            )
        return rows

    def total_match_stats(self, match: MatchStats) -> StatLine:
        """Aggregate all set stats into one total stat line."""
        total = StatLine()
        for set_stats in self._iter_set_stats(match):
            for field_obj in fields(StatLine):
                name = field_obj.name
                setattr(total, name, getattr(total, name) + getattr(set_stats, name))
        return total

    def start_match(self, player_ids: list[str]) -> str:
        """Create a match with empty stats for each player ID."""
        match_id = str(uuid4())
        self._matches[match_id] = {
            player_id: MatchStats(match_id=match_id, player_id=player_id)
            for player_id in player_ids
        }
        self._current_set_number[match_id] = 0
        self._action_history[match_id] = []
        self._match_status[match_id] = "in_progress"
        return match_id

    def end_match(self, match_id: str) -> dict[str, str]:
        """Mark a match as finished.

        Args:
            match_id: Match identifier.

        Returns:
            Match state containing match ID and status.
        """
        self._require_match(match_id)
        self._match_status[match_id] = "finished"
        return {"match_id": match_id, "status": self._match_status[match_id]}

    def finished_match_results(self) -> list[dict[str, Any]]:
        """Return summary rows for completed matches only.

        Returns:
            List of finished match rows.
        """
        rows: list[dict[str, Any]] = []
        for match_id in self._matches:
            if self._match_status.get(match_id, "in_progress") != "finished":
                continue
            rows.append(
                {
                    "match_id": match_id,
                    "status": "finished",
                    "current_set": self._current_set_number.get(match_id, 0),
                    "set_numbers": self.set_numbers(match_id),
                }
            )
        return rows

    def start_set(self, match_id: str) -> int:
        """Start the next set in a match and initialize per-player stat lines."""
        self._require_match(match_id)
        next_set = self._current_set_number[match_id] + 1
        self._current_set_number[match_id] = next_set
        for match in self._matches[match_id].values():
            match.sets.append(
                PlayerSetStats(player_id=match.player_id, set_number=next_set)
            )
        return next_set

    @log_action
    def record_stat(
        self,
        match_id: str,
        player_id: str,
        set_number: int,
        stat_name: str,
        value: int,
        update_callback: Callable[[StatLine, str, int], StatLine],
        player_name: str,
    ) -> tuple[StatLine, dict]:
        """Apply one stat action and append it to action history."""
        match = self._get_player_match(match_id, player_id)
        player_set = self._get_set(match, set_number)
        before = StatLine(**player_set.stats.__dict__)
        update_callback(player_set.stats, stat_name, value)
        changes = self._diff_changes(before, player_set.stats)
        action = self._build_action_entry(
            player_id=player_id,
            player_name=player_name,
            set_number=set_number,
            stat_name=stat_name,
            changes=changes,
        )
        self._action_history[match_id].append(action)
        return player_set.stats, action

    def undo_last_action(self, match_id: str) -> tuple[dict | None, int]:
        """Undo the most recent action for a match, if present."""
        self._require_match(match_id)
        history = self._action_history.get(match_id, [])
        if not history:
            return None, 0

        action = history.pop()
        match = self._get_player_match(match_id, action["player_id"])
        player_set = self._get_set(match, int(action["set_number"]))
        reversed_changes: dict[str, int] = {}
        for field_obj in fields(StatLine):
            field_name = field_obj.name
            delta = int(action["changes"].get(field_name, 0))
            if delta == 0:
                continue
            current_value = getattr(player_set.stats, field_name)
            next_value = max(0, current_value - delta)
            if next_value < current_value - delta:
                self._logger.warning(
                    "Undo clamped stat to zero: match=%s player=%s set=%s field=%s",
                    match_id,
                    action["player_id"],
                    action["set_number"],
                    field_name,
                )
            setattr(player_set.stats, field_name, next_value)
            reversed_changes[field_name] = -delta

        undone = {
            "player_name": action["player_name"],
            "set_number": action["set_number"],
            "action": action["stat_label"],
            "changes": reversed_changes,
        }
        return undone, len(history)

    def recent_history(self, match_id: str, limit: int = 10) -> list[dict]:
        """Return recent action history in descending time order."""
        self._require_match(match_id)
        history = self._action_history.get(match_id, [])
        rows = list(reversed(history[-limit:]))
        return [
            {
                "action_id": row["action_id"],
                "player_name": row["player_name"],
                "set_number": row["set_number"],
                "stat_label": row["stat_label"],
                "timestamp": row["timestamp"],
            }
            for row in rows
        ]

    def live_set_stats(self, match_id: str) -> dict[str, dict]:
        """Return current-set stats for each player in a match."""
        self._require_match(match_id)
        current_set = self._current_set_number[match_id]
        if current_set == 0:
            raise InvalidStatError("No active set. Start a set first.")
        result: dict[str, dict] = {}
        for player_id, match in self._matches[match_id].items():
            set_stats = self._get_set(match, current_set).stats
            result[player_id] = {"set_number": current_set, "stats": set_stats.__dict__}
        return result

    def set_stats(self, match_id: str, set_number: int) -> dict[str, dict]:
        """Return stats for one specific set across all players."""
        self._require_match(match_id)
        result: dict[str, dict] = {}
        for player_id, match in self._matches[match_id].items():
            set_line = self._get_set(match, set_number).stats
            result[player_id] = {"set_number": set_number, "stats": set_line.__dict__}
        return result

    def total_stats(self, match_id: str) -> dict[str, StatLine]:
        """Return match totals for each player."""
        self._require_match(match_id)
        return {
            player_id: self.total_match_stats(match)
            for player_id, match in self._matches[match_id].items()
        }

    def roster_rows(
        self,
        match_id: str,
        player_names: dict[str, str],
    ) -> list[dict]:
        """Build per-player rows for set-by-set and total exports."""
        self._require_match(match_id)
        rows: list[dict] = []
        totals = self.total_stats(match_id)
        for player_id, match in self._matches[match_id].items():
            row = {
                "player_id": player_id,
                "player_name": player_names.get(player_id, player_id),
            }
            for set_item in match.sets:
                row[f"set_{set_item.set_number}"] = set_item.stats.__dict__
            row["total"] = totals[player_id].__dict__
            rows.append(row)
        return rows

    def efficiency_summary(self, match_id: str) -> dict[str, dict]:
        """Return hitting efficiency by set and total for each player."""
        self._require_match(match_id)
        output: dict[str, dict] = {}
        for player_id, match in self._matches[match_id].items():
            by_set: list[dict] = []
            for set_item in match.sets:
                efficiency = self.hitting_efficiency(set_item.stats)
                by_set.append(
                    {
                        "set_number": set_item.set_number,
                        "hitting_efficiency": efficiency,
                    }
                )
            total_line = self.total_match_stats(match)
            total_efficiency = self.hitting_efficiency(total_line)
            output[player_id] = {"by_set": by_set, "total": total_efficiency}
        return output

    def current_set_number(self, match_id: str) -> int:
        """Return currently active set number for a match."""
        self._require_match(match_id)
        return self._current_set_number[match_id]

    def set_numbers(self, match_id: str) -> list[int]:
        """Return all existing set numbers for a match."""
        self._require_match(match_id)
        count = self._current_set_number[match_id]
        return list(range(1, count + 1))

    def performance_summary(self, match_id: str) -> dict[str, dict]:
        """Return aggregate performance metrics for each player."""
        self._require_match(match_id)
        summary: dict[str, dict] = {}
        for player_id, match in self._matches[match_id].items():
            total = self.total_match_stats(match)
            efficiency = self.hitting_efficiency(total)
            kill_pct = self.kill_percentage(total)
            summary[player_id] = {
                "hitting_efficiency": efficiency,
                "kill_percentage": kill_pct,
                "ace_percentage": self.ace_percentage(total),
                "serve_error_percentage": self.serve_error_percentage(total),
                "kills_per_set": self.kills_per_set(match),
                "assists_per_set": self.assists_per_set(match),
                "blocks_per_set": self.blocks_per_set(match),
                "aces_per_set": self.aces_per_set(match),
                "digs_per_set": self.digs_per_set(match),
                "passing_average": self.passing_average(total),
            }
        return summary

    def export_state(self) -> dict[str, Any]:
        """Serialize full engine state for JSON persistence."""
        matches_payload: dict[str, dict] = {}
        for match_id, player_matches in self._matches.items():
            matches_payload[match_id] = {}
            for player_id, match_stats in player_matches.items():
                matches_payload[match_id][player_id] = {
                    "match_id": match_stats.match_id,
                    "player_id": match_stats.player_id,
                    "sets": [
                        {
                            "player_id": set_item.player_id,
                            "set_number": set_item.set_number,
                            "stats": set_item.stats.__dict__,
                        }
                        for set_item in match_stats.sets
                    ],
                }
        return {
            "current_set_number": self._current_set_number,
            "matches": matches_payload,
            "action_history": self._action_history,
            "match_status": self._match_status,
        }

    def import_state(self, state: dict[str, Any]) -> None:
        """Hydrate engine state from persisted payload."""
        self._matches = {}
        self._current_set_number = {}
        self._action_history = {}
        self._match_status = {}
        if not state:
            return
        raw_current = state.get("current_set_number", {})
        self._current_set_number = {
            str(match_id): int(set_number)
            for match_id, set_number in raw_current.items()
        }
        raw_matches = state.get("matches", {})
        for match_id, raw_player_matches in raw_matches.items():
            self._matches[match_id] = {}
            for player_id, raw_match in raw_player_matches.items():
                sets: list[PlayerSetStats] = []
                for raw_set in raw_match.get("sets", []):
                    raw_stats = dict(raw_set["stats"])
                    # Migration: renamed legacy `attempts` field to `attacks`.
                    if "attacks" not in raw_stats and "attempts" in raw_stats:
                        raw_stats["attacks"] = raw_stats.pop("attempts")
                    sets.append(
                        PlayerSetStats(
                            player_id=raw_set["player_id"],
                            set_number=int(raw_set["set_number"]),
                            stats=StatLine(**raw_stats),
                        )
                    )
                self._matches[match_id][player_id] = MatchStats(
                    match_id=raw_match["match_id"],
                    player_id=raw_match["player_id"],
                    sets=sets,
                )
        raw_history = state.get("action_history", {})
        for match_id, rows in raw_history.items():
            self._action_history[match_id] = list(rows)
        raw_status = state.get("match_status", {})
        for match_id in self._matches:
            self._match_status[match_id] = str(
                raw_status.get(match_id, "in_progress")
            )
        for match_id in self._matches:
            if match_id not in self._action_history:
                self._action_history[match_id] = []

    def _average_for_set_stat(self, match: MatchStats, stat_name: str) -> float:
        """Compute simple per-set average for one stat field."""
        stats_lines = list(self._iter_set_stats(match))
        if not stats_lines:
            return 0.0
        total = sum(getattr(line, stat_name) for line in stats_lines)
        return total / len(stats_lines)

    def _diff_changes(self, before: StatLine, after: StatLine) -> dict[str, int]:
        """Calculate non-zero deltas between two stat snapshots."""
        changes: dict[str, int] = {}
        for field_obj in fields(StatLine):
            field_name = field_obj.name
            delta = getattr(after, field_name) - getattr(before, field_name)
            if delta != 0:
                changes[field_name] = int(delta)
        return changes

    def _build_action_entry(
        self,
        player_id: str,
        player_name: str,
        set_number: int,
        stat_name: str,
        changes: dict[str, int],
    ) -> dict:
        """Construct one immutable action-history entry."""
        return {
            "action_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "player_id": player_id,
            "player_name": player_name,
            "set_number": set_number,
            "stat_name": stat_name,
            "stat_label": self._stat_label(stat_name),
            "changes": changes,
        }

    def _stat_label(self, stat_name: str) -> str:
        """Map stat keys to UI-friendly labels."""
        labels = {
            "kills": "Kill",
            "attack_errors": "Attack Error",
            "attacks": "Attack Attempt",
            "assists": "Assist",
            "digs": "Dig",
            "solo_blocks": "Solo Block",
            "assist_blocks": "Assist Block",
            "block_errors": "Block Error",
            "aces": "Ace",
            "serve_errors": "Serve Error",
            "serve_attempts": "Serve Attempt",
            "pass_3": "Pass 3",
            "pass_2": "Pass 2",
            "pass_1": "Pass 1",
            "pass_0": "Pass 0",
        }
        return labels.get(stat_name, stat_name)

    def _require_match(self, match_id: str) -> None:
        """Ensure a match exists and has initialized history."""
        if match_id not in self._matches:
            raise InvalidStatError(f"Match '{match_id}' does not exist.")
        if match_id not in self._action_history:
            self._action_history[match_id] = []

    def _get_player_match(self, match_id: str, player_id: str) -> MatchStats:
        """Return one player's match record or raise if unavailable."""
        self._require_match(match_id)
        try:
            return self._matches[match_id][player_id]
        except KeyError as error:
            raise PlayerNotFoundError(
                f"Player '{player_id}' not found in this match."
            ) from error

    def _get_set(self, match: MatchStats, set_number: int) -> PlayerSetStats:
        """Find a specific set record in a player's match data."""
        for set_item in match.sets:
            if set_item.set_number == set_number:
                return set_item
        raise InvalidStatError(f"Set {set_number} not started for this player.")
