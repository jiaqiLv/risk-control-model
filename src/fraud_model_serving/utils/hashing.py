"""Hashing utilities for node ID mapping."""

import hashlib
from typing import Dict


def hash_to_index(node_id: str, max_index: int) -> int:
    """Hash a node ID to an index in range [0, max_index).

    Args:
        node_id: Node identifier string
        max_index: Maximum index (exclusive)

    Returns:
        Integer index in range [0, max_index)
    """
    hash_bytes = hashlib.md5(node_id.encode()).digest()
    hash_int = int.from_bytes(hash_bytes, byteorder="big")
    return hash_int % max_index


class NodeIndexMap:
    """Bidirectional mapping between node IDs and continuous indices."""

    def __init__(self) -> None:
        """Initialize empty mapping."""
        self._id_to_idx: Dict[str, int] = {}
        self._idx_to_id: Dict[int, str] = {}
        self._next_idx = 0

    def get_or_create_index(self, node_id: str) -> int:
        """Get existing index or create new one for node ID.

        Args:
            node_id: Node identifier string

        Returns:
            Integer index for this node ID
        """
        if node_id not in self._id_to_idx:
            idx = self._next_idx
            self._id_to_idx[node_id] = idx
            self._idx_to_id[idx] = node_id
            self._next_idx += 1
            return idx
        return self._id_to_idx[node_id]

    def get_index(self, node_id: str) -> int | None:
        """Get index for node ID if exists.

        Args:
            node_id: Node identifier string

        Returns:
            Integer index or None if not found
        """
        return self._id_to_idx.get(node_id)

    def get_node_id(self, idx: int) -> str | None:
        """Get node ID for index if exists.

        Args:
            idx: Integer index

        Returns:
            Node ID string or None if not found
        """
        return self._idx_to_id.get(idx)

    def size(self) -> int:
        """Get number of mapped nodes."""
        return len(self._id_to_idx)

    def clear(self) -> None:
        """Clear all mappings."""
        self._id_to_idx.clear()
        self._idx_to_id.clear()
        self._next_idx = 0
