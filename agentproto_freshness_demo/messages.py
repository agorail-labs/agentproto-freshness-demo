"""Messages passed between the three agents.

A message here is a plain stand-in for a dialog. It is not A2A or any
other protocol; the label saying so travels in every message's metadata
so no example output can be mistaken for a protocol trace.
"""

from __future__ import annotations

from dataclasses import dataclass, field

DIALOG_LABEL = "plain stand-in for a dialog; not A2A or any other protocol"
AUTHORITY_ID = "simulated-authority"


@dataclass
class Message:
    sender: str
    recipient: str
    kind: str
    payload: dict
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "sender": self.sender,
            "recipient": self.recipient,
            "kind": self.kind,
            "payload": self.payload,
            "metadata": self.metadata,
        }


def base_metadata(mode: str) -> dict:
    return {"dialog": DIALOG_LABEL, "mode": mode}
