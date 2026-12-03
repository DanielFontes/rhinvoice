"""Last-document deletion must rewind all affected sequences or leave everything intact."""

from contextlib import nullcontext
from dataclasses import replace
from datetime import UTC, date, datetime
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock
from uuid import uuid4

from rhinvoice.application.document.handlers import DocumentHandlers
from rhinvoice.domain.document.document import DocumentOrigin, DocumentType
from rhinvoice.domain.numbering.sequence import NumberSequence, SequenceKind
from rhinvoice.domain.shared.clock import FixedClock
from rhinvoice.domain.shared.errors import ValidationError


class LastDocumentRemovalTests(TestCase):
    def setUp(self) -> None:
        self.uow = Mock()
        self.uow.company.get.return_value = SimpleNamespace(fiscal_year_start_month=1)
        self.uow.documents.has_newer_numbered.return_value = False
        self.clock = FixedClock(datetime(2026, 12, 1, tzinfo=UTC))
        self.handlers = DocumentHandlers(lambda: nullcontext(self.uow), self.clock)
        self.invoice = self.document(DocumentType.INVOICE, "R20260043")
        self.cancellation = self.document(DocumentType.CANCELLATION, "S20260005")
        self.cancellation.source_id = self.invoice.id
        self.invoice_sequence = replace(
            NumberSequence.default(SequenceKind.INVOICE), next_value=44, last_year=2026
        )
        self.cancellation_sequence = replace(
            NumberSequence.default(SequenceKind.CANCELLATION), next_value=6, last_year=2026
        )
        self.uow.sequences.list.return_value = [
            self.invoice_sequence, self.cancellation_sequence
        ]
        docs = {item.id: item for item in (self.invoice, self.cancellation)}
        self.uow.documents.get.side_effect = lambda key, **kwargs: docs.get(key)

    @staticmethod
    def document(kind: DocumentType, number: str) -> SimpleNamespace:
        return SimpleNamespace(
            id=uuid4(), type=kind, number=number, origin=DocumentOrigin.RHINVOICE,
            content=SimpleNamespace(issue_date=date(2026, 12, 1), customer_id=uuid4()),
            cancelled_by_id=None, source_id=None,
        )

    def assert_untouched(self) -> None:
        self.uow.documents.delete_numbered.assert_not_called()
        self.uow.sequences.save.assert_not_called()
        self.uow.commit.assert_not_called()

    def test_invoice_and_cancellation_are_deleted_and_rewound_together(self) -> None:
        self.invoice.cancelled_by_id = self.cancellation.id
        self.handlers.delete_last(self.invoice.id)
        self.uow.documents.lock_for_removal.assert_called_once()
        self.uow.documents.delete_numbered.assert_called_once_with([
            self.cancellation.id, self.invoice.id
        ])
        self.assertEqual(
            [call.args[0].next_value for call in self.uow.sequences.save.call_args_list],
            [5, 43],
        )
        self.uow.commit.assert_called_once()

    def test_newer_cancellation_prevents_deleting_either_document(self) -> None:
        self.invoice.cancelled_by_id = self.cancellation.id
        self.uow.sequences.list.return_value = [
            self.invoice_sequence, replace(self.cancellation_sequence, next_value=7)
        ]
        with self.assertRaises(ValidationError):
            self.handlers.delete_last(self.invoice.id)
        self.assert_untouched()

    def test_new_invoice_since_confirmation_prevents_deletion(self) -> None:
        self.assertIsNone(self.handlers.removal_check(self.invoice.id))
        self.uow.documents.has_newer_numbered.return_value = True
        with self.assertRaises(ValidationError):
            self.handlers.delete_last(self.invoice.id)
        self.assert_untouched()

    def test_changed_sequence_format_prevents_resetting_an_unrelated_counter(self) -> None:
        self.uow.sequences.list.return_value = [
            replace(self.invoice_sequence, pattern="INV-{YYYY}-{NNNN}")
        ]
        with self.assertRaises(ValidationError):
            self.handlers.delete_last(self.invoice.id)
        self.assert_untouched()

    def test_last_quote_can_be_deleted(self) -> None:
        quote = self.document(DocumentType.QUOTE, "A20260003")
        self.uow.documents.get.side_effect = None
        self.uow.documents.get.return_value = quote
        self.uow.sequences.list.return_value = [
            replace(NumberSequence.default(SequenceKind.QUOTE), next_value=4, last_year=2026)
        ]
        self.handlers.delete_last(quote.id)
        self.uow.documents.delete_numbered.assert_called_once_with([quote.id])
        self.assertEqual(self.uow.sequences.save.call_args.args[0].next_value, 3)

    def test_first_number_of_new_year_is_released_in_that_year(self) -> None:
        self.invoice.number = "R20260001"
        self.uow.sequences.list.return_value = [
            replace(self.invoice_sequence, next_value=2)
        ]
        self.handlers.delete_last(self.invoice.id)
        rewound = self.uow.sequences.save.call_args.args[0]
        self.assertEqual(rewound.preview(date(2026, 12, 2), start_month=1), "R20260001")

    def test_imported_invoice_cannot_reset_an_owned_sequence(self) -> None:
        self.invoice.origin = DocumentOrigin.IMPORTED
        with self.assertRaises(ValidationError):
            self.handlers.delete_last(self.invoice.id)
        self.assert_untouched()

    def test_failed_delete_does_not_save_rewound_sequences(self) -> None:
        self.uow.documents.delete_numbered.side_effect = RuntimeError("delete failed")
        with self.assertRaises(RuntimeError):
            self.handlers.delete_last(self.invoice.id)
        self.uow.sequences.save.assert_not_called()
        self.uow.commit.assert_not_called()
