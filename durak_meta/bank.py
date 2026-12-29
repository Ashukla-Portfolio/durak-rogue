"""The chip bank (F-22, S-22.1).

A profile record carries the bank balance (T-22.1.1) beside the chips
the player carries in a wallet; deposits and withdrawals move chips
between them (T-22.1.2). Every write goes through one atomic save - a
temp file in the same directory, flushed and fsynced, then os.replace
over the record, then the directory fsynced - so a crash at any write
point leaves either the old or the new record on disk and chips are
never lost or duplicated (T-22.1.3).

E-08 grows the profile into named profiles, unlocks and card backs;
this slice is what F-22 needs. The bank screens (S-22.2, S-22.3) are UI
content and wait on E-04.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass


class BankError(RuntimeError):
    """An operation the bank's state does not allow (negative amounts,
    insufficient chips)."""


@dataclass
class Profile:
    """The persistent player record (T-22.1.1: the bank field).

    bank holds the chips deposited at the bank; wallet holds the chips
    the player carries between runs. Both live in one record so a
    transfer is a single atomic write (T-22.1.3).
    """

    name: str = "Player"
    bank: int = 0
    wallet: int = 0

    def to_json(self) -> str:
        return json.dumps(
            {"name": self.name, "bank": self.bank, "wallet": self.wallet}, indent=2
        )

    @classmethod
    def from_json(cls, text: str) -> "Profile":
        data = json.loads(text)
        return cls(
            name=data.get("name", "Player"),
            bank=int(data.get("bank", 0)),
            wallet=int(data.get("wallet", 0)),
        )

    def save(self, path: str) -> None:
        """Atomic write (T-22.1.3): temp file + fsync + os.replace +
        directory fsync. A crash at any point leaves the old record
        intact; the temp file is removed when a write fails."""
        data = self.to_json()
        directory = os.path.dirname(os.path.abspath(path)) or "."
        fd, tmp = tempfile.mkstemp(dir=directory, prefix=".profile-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        dir_fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)

    @classmethod
    def load(cls, path: str) -> "Profile":
        """Read the record; FileNotFoundError when it does not exist."""
        with open(path) as handle:
            return cls.from_json(handle.read())

    # -- T-22.1.2: deposits and withdrawals -------------------------------

    def deposit(self, amount: int, path: str) -> None:
        """Move chips from the wallet into the bank and save. The record
        is only updated once the save succeeded, so a failed write leaves
        the in-memory profile as it was (T-22.1.3)."""
        if amount < 0:
            raise BankError("a deposit cannot be negative")
        if amount > self.wallet:
            raise BankError("the wallet holds fewer chips than the deposit")
        updated = Profile(
            name=self.name, bank=self.bank + amount, wallet=self.wallet - amount
        )
        updated.save(path)
        self.bank, self.wallet = updated.bank, updated.wallet

    def withdraw(self, amount: int, path: str) -> None:
        """Move chips from the bank into the wallet and save."""
        if amount < 0:
            raise BankError("a withdrawal cannot be negative")
        if amount > self.bank:
            raise BankError("the bank holds fewer chips than the withdrawal")
        updated = Profile(
            name=self.name, bank=self.bank - amount, wallet=self.wallet + amount
        )
        updated.save(path)
        self.bank, self.wallet = updated.bank, updated.wallet