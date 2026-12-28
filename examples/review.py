"""Run with Python 3.9+. Fictional data, no network or third-party packages."""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Claim:
    number: str
    revision: int
    amount_fen: int

    def revise(self, amount_fen: int) -> "Claim":
        return replace(self, revision=self.revision + 1, amount_fen=amount_fen)


def status(claim: Claim, approvals: set[Claim]) -> str:
    # An approval applies only to the exact snapshot that was reviewed.
    return "APPROVED" if claim in approvals else "REVIEW REQUIRED"


if __name__ == "__main__":
    original = Claim("DEMO-01", 1, 12000)
    approvals = {original}
    updated = original.revise(18000)
    for item in (original, updated):
        print(f"v{item.revision}   CNY {item.amount_fen / 100:g}   {status(item, approvals)}")
    assert status(updated, approvals) == "REVIEW REQUIRED"
    assert status(updated.revise(12000), approvals) == "REVIEW REQUIRED"
    assert status(replace(original, number="DEMO-02"), approvals) == "REVIEW REQUIRED"
    approvals.add(updated)
    assert status(updated, approvals) == "APPROVED"
