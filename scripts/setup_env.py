"""Create local credentials once, never overwrite an existing configuration."""

import secrets
from pathlib import Path

if __name__ == "__main__":
    token = secrets.token_hex(24)
    template = Path(".env.example").read_text()
    with Path(".env").open("x") as config:
        config.write(
            template.replace("PASSWORD=", "PASSWORD=" + token).replace(
                "REPLACE_ME", token
            )
        )
