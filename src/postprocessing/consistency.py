"""Correction prudente des incohérences de transition entre roues."""

from __future__ import annotations


def apply_rollover_consistency(
    text: str,
    digit_confidences: list[float],
    low_confidence: float = 0.4,
    lower_wheel_zero_confidence: float = 0.8,
) -> str:
    """Corrige un 9 incertain lorsque la roue inférieure fiable vient de passer à 0."""
    if len(text) != 5 or not text.isdigit() or len(digit_confidences) != 5:
        raise ValueError("Il faut un index et cinq confiances par chiffre.")
    digits = [int(char) for char in text]
    for position in range(3, -1, -1):
        if (
            digits[position] == 9
            and digits[position + 1] == 0
            and digit_confidences[position] < low_confidence
            and digit_confidences[position + 1] >= lower_wheel_zero_confidence
        ):
            corrected = digits.copy()
            corrected[position] = 0
            carry = position - 1
            while carry >= 0 and corrected[carry] == 9:
                corrected[carry] = 0
                carry -= 1
            if carry >= 0:
                corrected[carry] += 1
            else:
                continue
            digits = corrected
    return "".join(str(digit) for digit in digits)
