"""Flask application factory and API routes."""

from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request

from volleyball_app.exceptions import (
    DuplicatePlayerError,
    InvalidStatError,
    PlayerNotFoundError,
    ValidationError,
)
from volleyball_app.game_manager import GameManager
from volleyball_app.player_manager import PlayerManager
from volleyball_app.stats_engine import StatsEngine
from volleyball_app.storage import JsonStorage
from volleyball_app.validators import apply_stat_update


def create_app(
    storage_path: str | None = None,
    match_storage_path: str | None = None,
) -> Flask:
    """Create and configure the Flask application instance.

    Args:
        storage_path: Optional player storage JSON path.
        match_storage_path: Optional match storage JSON path.

    Returns:
        Configured Flask app instance.
    """
    app = Flask(__name__, template_folder="templates")
    data_path = storage_path or str(Path("data") / "players.json")
    match_path = match_storage_path or str(Path("data") / "matches.json")
    stats_engine = StatsEngine()
    match_storage = JsonStorage(match_path)
    manager = PlayerManager(
        storage=JsonStorage(data_path),
        stats_engine=stats_engine,
        game_manager=GameManager(),
    )
    app.config["PLAYER_MANAGER"] = manager
    app.config["STATS_ENGINE"] = stats_engine
    app.config["MATCH_STORAGE"] = match_storage

    with match_storage as store:
        raw_match_rows = store.load()
    match_state = raw_match_rows[0] if raw_match_rows else {}
    stats_engine.import_state(match_state)

    def persist_match_state() -> None:
        """Persist in-memory match state to JSON."""
        payload = stats_engine.export_state()
        with match_storage as store:
            store.save([payload])

    def error_payload(message: str, code: str) -> dict[str, str]:
        """Build standard API error response payload."""
        return {"error": message, "code": code}

    def exception_code(error: Exception, fallback: str) -> str:
        """Resolve exception code from custom exception class metadata."""
        return str(getattr(error, "code", fallback))

    def require_field(data: dict[str, Any], key: str) -> Any:
        """Require a field in request JSON payload.

        Args:
            data: Parsed request payload.
            key: Required key name.

        Returns:
            Field value.

        Raises:
            InvalidStatError: If the key is missing.
        """
        if key not in data:
            raise InvalidStatError(f"{key} is required")
        return data[key]

    @app.errorhandler(ValidationError)
    def handle_validation(error: ValidationError):
        """Handle validation errors with JSON response."""
        return jsonify(error_payload(str(error), exception_code(error, "VALIDATION_ERROR"))), 400

    @app.errorhandler(DuplicatePlayerError)
    def handle_duplicate(error: DuplicatePlayerError):
        """Handle duplicate player errors with JSON response."""
        return jsonify(error_payload(str(error), exception_code(error, "DUPLICATE_PLAYER"))), 400

    @app.errorhandler(PlayerNotFoundError)
    def handle_not_found(error: PlayerNotFoundError):
        """Handle player not found errors with JSON response."""
        return jsonify(error_payload(str(error), exception_code(error, "PLAYER_NOT_FOUND"))), 404

    @app.errorhandler(InvalidStatError)
    def handle_invalid_stat(error: InvalidStatError):
        """Handle invalid stat errors with JSON response."""
        return jsonify(error_payload(str(error), exception_code(error, "INVALID_STAT"))), 400

    @app.errorhandler(KeyError)
    @app.errorhandler(TypeError)
    @app.errorhandler(ValueError)
    def handle_bad_request(error: Exception):
        """Handle malformed request payload errors with JSON response."""
        return jsonify(error_payload("Request payload is invalid.", "BAD_REQUEST")), 400

    @app.route("/")
    def index():
        """Render the single-page application shell."""
        try:
            return render_template("index.html")
        except (TypeError, ValueError) as error:
            return handle_bad_request(error)

    @app.route("/api/players", methods=["GET"])
    def list_players():
        """Return all players in roster order."""
        try:
            result = app.config["PLAYER_MANAGER"].list_players()
            return jsonify(result), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/players", methods=["POST"])
    def add_player():
        """Create a player from posted JSON payload."""
        try:
            data = request.get_json(silent=True) or {}
            name = require_field(data, "name")
            number = int(require_field(data, "number"))
            player = app.config["PLAYER_MANAGER"].add_player(name, number)
            return jsonify(player), 201
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/player/<string:player_id>", methods=["DELETE"])
    def remove_player(match_id: str, player_id: str):
        """Remove player from roster and active match state."""
        try:
            removed = app.config["PLAYER_MANAGER"].remove_player(player_id)
            persist_match_state()
            return jsonify(
                {
                    "removed": {
                        "player_id": removed.player_id,
                        "player_name": removed.name,
                    }
                }
            ), 200
        except PlayerNotFoundError:
            return jsonify(error_payload("Player not found", "PLAYER_NOT_FOUND")), 404

    @app.route("/api/players/<string:name>", methods=["GET"])
    def get_player(name: str):
        """Return one player by name."""
        try:
            player = app.config["PLAYER_MANAGER"].get_player(name)
            return jsonify(
                {"name": player.name, "number": player.number, "score": player.score}
            ), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/players/<string:name>/score", methods=["PATCH"])
    def add_points(name: str):
        """Add points to a player score."""
        try:
            data = request.get_json(silent=True) or {}
            points = int(require_field(data, "points"))
            updated = app.config["PLAYER_MANAGER"].add_points(name, points)
            return jsonify(updated), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/stats", methods=["GET"])
    def stats():
        """Return basic ranking rows for table rendering."""
        try:
            rows = [
                {"rank": rank, "name": player_name, "number": number, "score": score}
                for rank, player_name, number, score in
                app.config["PLAYER_MANAGER"].iter_stats_rows()
            ]
            return jsonify(rows), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/start", methods=["POST"])
    def start_match():
        """Start a new match for current roster."""
        try:
            player_ids = app.config["PLAYER_MANAGER"].list_player_ids()
            if not player_ids:
                raise ValidationError("Add at least one player before starting a match.")
            match_id = app.config["STATS_ENGINE"].start_match(player_ids)
            persist_match_state()
            return jsonify({"match_id": match_id}), 201
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/set/start", methods=["POST"])
    def start_set(match_id: str):
        """Start next set for an existing match."""
        try:
            set_number = app.config["STATS_ENGINE"].start_set(match_id)
            persist_match_state()
            return jsonify({"match_id": match_id, "set_number": set_number}), 201
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/stat", methods=["POST"])
    def record_stat(match_id: str):
        """Record one stat action for a player in a set."""
        try:
            data = request.get_json(silent=True) or {}
            player_id = str(require_field(data, "player_id"))
            set_number = int(require_field(data, "set_number"))
            stat_name = str(require_field(data, "stat_name"))
            value = int(require_field(data, "value"))
            player_names = app.config["PLAYER_MANAGER"].player_name_map()
            stat_line, action = app.config["STATS_ENGINE"].record_stat(
                match_id=match_id,
                player_id=player_id,
                set_number=set_number,
                stat_name=stat_name,
                value=value,
                update_callback=apply_stat_update,
                player_name=player_names.get(player_id, player_id),
            )
            persist_match_state()
            return jsonify(
                {"stats": stat_line.__dict__, "action_id": action["action_id"]}
            ), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/stat/last", methods=["DELETE"])
    def undo_last_stat(match_id: str):
        """Undo last recorded action for a match."""
        try:
            undone, remaining = app.config["STATS_ENGINE"].undo_last_action(match_id)
            if undone is None:
                return jsonify(error_payload("Nothing to undo", "EMPTY_HISTORY")), 400
            persist_match_state()
            return jsonify({"undone": undone, "history_remaining": remaining}), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/history", methods=["GET"])
    def history(match_id: str):
        """Return recent stat history rows for a match."""
        try:
            rows = app.config["STATS_ENGINE"].recent_history(match_id, limit=10)
            return jsonify(rows), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/end", methods=["POST"])
    def end_match(match_id: str):
        """Mark an active match as finished."""
        try:
            payload = app.config["STATS_ENGINE"].end_match(match_id)
            persist_match_state()
            return jsonify(payload), 200
        except (
            ValidationError,
            DuplicatePlayerError,
            PlayerNotFoundError,
            InvalidStatError,
        ):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/results", methods=["GET"])
    def match_results():
        """Return completed match rows for match results view."""
        try:
            rows = app.config["STATS_ENGINE"].finished_match_results()
            return jsonify(rows), 200
        except (
            ValidationError,
            DuplicatePlayerError,
            PlayerNotFoundError,
            InvalidStatError,
        ):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/live", methods=["GET"])
    def live(match_id: str):
        """Return current set live stats."""
        try:
            return jsonify(app.config["STATS_ENGINE"].live_set_stats(match_id)), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/set/<int:set_number>", methods=["GET"])
    def set_stats(match_id: str, set_number: int):
        """Return stat lines for a specific set."""
        try:
            result = app.config["STATS_ENGINE"].set_stats(match_id, set_number)
            return jsonify(result), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/totals", methods=["GET"])
    def totals(match_id: str):
        """Return total stats for each player in the match."""
        try:
            totals_by_player = app.config["STATS_ENGINE"].total_stats(match_id)
            output = {
                player_id: stat_line.__dict__
                for player_id, stat_line in totals_by_player.items()
            }
            return jsonify(output), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/roster", methods=["GET"])
    def roster(match_id: str):
        """Return expanded roster export rows with per-set totals."""
        try:
            names = app.config["PLAYER_MANAGER"].player_name_map()
            rows = app.config["STATS_ENGINE"].roster_rows(match_id, names)
            return jsonify(rows), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/efficiency", methods=["GET"])
    def efficiency(match_id: str):
        """Return hitting efficiency summary by set and total."""
        try:
            return jsonify(app.config["STATS_ENGINE"].efficiency_summary(match_id)), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    @app.route("/api/match/<string:match_id>/summary", methods=["GET"])
    def summary(match_id: str):
        """Return dashboard summary payload for the active match."""
        try:
            names = app.config["PLAYER_MANAGER"].player_name_map()
            metrics = app.config["STATS_ENGINE"].performance_summary(match_id)
            payload = {
                player_id: {"player_name": names.get(player_id, player_id), **metric}
                for player_id, metric in metrics.items()
            }
            return jsonify(
                {
                    "current_set": app.config["STATS_ENGINE"].current_set_number(match_id),
                    "set_numbers": app.config["STATS_ENGINE"].set_numbers(match_id),
                    "players": payload,
                }
            ), 200
        except (ValidationError, DuplicatePlayerError, PlayerNotFoundError, InvalidStatError):
            raise
        except (TypeError, ValueError, KeyError) as error:
            return handle_bad_request(error)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
