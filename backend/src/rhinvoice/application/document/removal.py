"""Rewind the last number only when it still identifies the selected document."""

from dataclasses import replace

from rhinvoice.domain.document.document import Document, DocumentOrigin
from rhinvoice.domain.numbering.sequence import NumberSequence
from rhinvoice.domain.shared.errors import ValidationError


def rewind_number(
    document: Document, sequence: NumberSequence, start_month: int
) -> NumberSequence:
    if document.origin is not DocumentOrigin.RHINVOICE:
        raise ValidationError(
            "document", "Imported documents cannot release a number.", code="delete_imported"
        )
    if document.number is None or document.content.issue_date is None:
        raise ValidationError("document", "The document has no issued number.")
    if sequence.next_value <= 1:
        raise ValidationError(
            "document", "The number sequence cannot be rewound.", code="delete_sequence_changed"
        )
    previous = replace(sequence, next_value=sequence.next_value - 1)
    if previous.preview(document.content.issue_date, start_month=start_month) != document.number:
        raise ValidationError(
            "document", "This is not the last number of the current number sequence.",
            code="delete_not_last",
        )
    return previous
