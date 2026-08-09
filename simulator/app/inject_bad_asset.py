"""One-shot item-1.5 MQTT injector, run beside the normal simulator service."""

from __future__ import annotations

import json

from .config import get_settings
from .publish import publish_bad_asset_once


def main() -> None:
    """Publish one invalid-Asset-ID envelope and print its correlation record."""
    cfg = get_settings()
    envelope = publish_bad_asset_once(cfg)
    print(
        json.dumps(
            {
                "published": 1,
                "run_id": envelope.run_id,
                "message_id": envelope.message_id,
                "asset_id": envelope.asset_id,
                "topic": f"{cfg.topic_prefix}/{envelope.asset_id}",
                "qos": 1,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
