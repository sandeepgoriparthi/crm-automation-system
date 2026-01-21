from datetime import datetime
from typing import Optional
from enum import Enum


class ConflictStrategy(str, Enum):
    LAST_WRITE_WINS = "last_write_wins"
    SOURCE_WINS = "source_wins"
    TARGET_WINS = "target_wins"
    MERGE = "merge"
    MANUAL = "manual"


class ConflictResolver:
    """
    Handles data conflicts during sync operations.
    """

    def __init__(self, strategy: ConflictStrategy = ConflictStrategy.LAST_WRITE_WINS):
        self.strategy = strategy
        self._conflict_log: list = []

    def resolve(
        self,
        source_record: dict,
        target_record: dict,
        field: str
    ) -> tuple:
        """
        Resolve a field-level conflict between source and target records.

        Args:
            source_record: Record from source platform
            target_record: Record from target platform
            field: Field with conflict

        Returns:
            Tuple of (resolved_value, resolution_details)
        """
        source_value = source_record.get(field)
        target_value = target_record.get(field)

        # No conflict if values are equal
        if source_value == target_value:
            return source_value, {"conflict": False}

        if self.strategy == ConflictStrategy.LAST_WRITE_WINS:
            return self._resolve_last_write_wins(
                source_record, target_record, field
            )

        elif self.strategy == ConflictStrategy.SOURCE_WINS:
            return source_value, {
                "conflict": True,
                "resolution": "source_wins",
                "source_value": source_value,
                "target_value": target_value
            }

        elif self.strategy == ConflictStrategy.TARGET_WINS:
            return target_value, {
                "conflict": True,
                "resolution": "target_wins",
                "source_value": source_value,
                "target_value": target_value
            }

        elif self.strategy == ConflictStrategy.MERGE:
            return self._resolve_merge(source_record, target_record, field)

        elif self.strategy == ConflictStrategy.MANUAL:
            return None, {
                "conflict": True,
                "resolution": "manual_required",
                "source_value": source_value,
                "target_value": target_value
            }

        return source_value, {"conflict": True, "resolution": "default_source"}

    def _resolve_last_write_wins(
        self,
        source_record: dict,
        target_record: dict,
        field: str
    ) -> tuple:
        """Resolve using last write wins strategy."""
        source_time = self._parse_timestamp(source_record.get("Modified_Time") or
                                           source_record.get("dateUpdated") or
                                           source_record.get("updated_at"))
        target_time = self._parse_timestamp(target_record.get("Modified_Time") or
                                           target_record.get("dateUpdated") or
                                           target_record.get("updated_at"))

        source_value = source_record.get(field)
        target_value = target_record.get(field)

        if source_time and target_time:
            if source_time >= target_time:
                winner = "source"
                resolved = source_value
            else:
                winner = "target"
                resolved = target_value
        else:
            # Default to source if timestamps unavailable
            winner = "source"
            resolved = source_value

        return resolved, {
            "conflict": True,
            "resolution": "last_write_wins",
            "winner": winner,
            "source_value": source_value,
            "target_value": target_value,
            "source_time": source_time.isoformat() if source_time else None,
            "target_time": target_time.isoformat() if target_time else None
        }

    def _resolve_merge(
        self,
        source_record: dict,
        target_record: dict,
        field: str
    ) -> tuple:
        """Resolve using merge strategy."""
        source_value = source_record.get(field)
        target_value = target_record.get(field)

        # For lists/tags, merge unique values
        if isinstance(source_value, list) and isinstance(target_value, list):
            merged = list(set(source_value + target_value))
            return merged, {
                "conflict": True,
                "resolution": "merged_lists",
                "source_value": source_value,
                "target_value": target_value
            }

        # For strings that might be comma-separated lists
        if isinstance(source_value, str) and isinstance(target_value, str):
            if "," in source_value or "," in target_value:
                source_items = [s.strip() for s in source_value.split(",")]
                target_items = [t.strip() for t in target_value.split(",")]
                merged = list(set(source_items + target_items))
                return ",".join(merged), {
                    "conflict": True,
                    "resolution": "merged_csv",
                    "source_value": source_value,
                    "target_value": target_value
                }

        # For non-mergeable fields, use source (with conflict flag)
        return source_value, {
            "conflict": True,
            "resolution": "merge_not_possible_using_source",
            "source_value": source_value,
            "target_value": target_value
        }

    def _parse_timestamp(self, timestamp) -> Optional[datetime]:
        """Parse various timestamp formats."""
        if timestamp is None:
            return None

        if isinstance(timestamp, datetime):
            return timestamp

        if isinstance(timestamp, str):
            formats = [
                "%Y-%m-%dT%H:%M:%S.%fZ",
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d %H:%M:%S"
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(timestamp, fmt)
                except ValueError:
                    continue

        return None

    def resolve_record(
        self,
        source_record: dict,
        target_record: dict,
        fields: list = None
    ) -> dict:
        """
        Resolve conflicts for an entire record.

        Args:
            source_record: Full record from source platform
            target_record: Full record from target platform
            fields: Specific fields to resolve (None = all fields)

        Returns:
            Merged record with conflict resolution applied
        """
        if fields is None:
            fields = list(set(source_record.keys()) | set(target_record.keys()))

        resolved_record = {}
        conflict_details = {}

        for field in fields:
            # Skip internal/system fields
            if field.startswith("_") or field in ["id", "Created_Time", "dateAdded"]:
                continue

            if field in source_record or field in target_record:
                resolved_value, details = self.resolve(
                    source_record, target_record, field
                )
                resolved_record[field] = resolved_value
                if details.get("conflict"):
                    conflict_details[field] = details

        result = {
            "resolved_record": resolved_record,
            "had_conflicts": len(conflict_details) > 0,
            "conflict_count": len(conflict_details),
            "conflict_details": conflict_details
        }

        if conflict_details:
            self._conflict_log.append({
                "timestamp": datetime.utcnow().isoformat(),
                "strategy": self.strategy.value,
                "conflicts": conflict_details
            })

        return result

    def get_conflict_log(self) -> list:
        """Get conflict resolution log."""
        return self._conflict_log

    def clear_conflict_log(self):
        """Clear conflict log."""
        self._conflict_log = []
