# Topic: Remove QR codes from PDF documents - take the payment code off a paid invoice, remove the access codes of a
# re-issued ticket while keeping its calendar code, and clear a revoked certificate's verification code from every page.
# Uses GroupDocs.Signature for Python via .NET. All names, numbers and addresses in this sample are fictional.

import os
import shutil
import sys

import groupdocs.signature as gs
from groupdocs.signature import Signature
from groupdocs.signature.domain import SignatureType
from groupdocs.signature.options import QrCodeSearchOptions

DOCS = "documents"
RESULT = "Result"


def apply_license() -> None:
    # Point this at your .lic file to remove evaluation limits.
    # Get a free temporary licence: https://purchase.groupdocs.com/temporary-license
    license_path = "REPLACE_WITH_YOUR_LICENSE_PATH"
    if os.path.exists(license_path):
        gs.License().set_license(license_path)
        print("[license] applied")
    else:
        print("[license] no licence set - running in evaluation mode")


def remove_payment_qr_from_paid_invoice(source_path: str, output_path: str) -> bool:
    """
    Removes the SEPA payment QR code from an invoice that has been paid, so the archived copy cannot be paid twice.

    Remarks:
        delete() saves the change into the document that was opened, so the invoice is copied to the output path
        first and only the copy is changed. search() with QrCodeSearchOptions finds the QR codes; the payment code
        is the one whose text starts with "BCD", the service tag of the EPC payment format. Passing one found
        signature to delete() returns True when it was removed.
    """
    shutil.copyfile(source_path, output_path)
    with Signature(output_path) as signature:
        options = QrCodeSearchOptions()
        options.all_pages = True
        found = signature.search([options]).signatures
        payment = next((qr for qr in found if (qr.text or "").startswith("BCD")), None)
        if payment is None:
            print("Invoice: no payment QR code found")
            return False

        removed = signature.delete(payment)
        print(f"Invoice: payment QR code on page {payment.page_number} removed: {removed} -> {output_path}")
        return removed


def remove_ticket_access_codes(source_path: str, output_path: str) -> int:
    """
    Removes the entrance QR code and the Aztec stub code from a ticket that was re-issued, and keeps its
    "add to calendar" code.

    Remarks:
        QrCodeSearchOptions finds both symbologies, QR and Aztec. The calendar code is recognised by its payload,
        which starts with "BEGIN:VEVENT"; every other code on the ticket is an access code and goes into the list.
        One delete() call takes the whole list and returns a DeleteResult: succeeded holds the removed codes and
        failed the ones that could not be removed.
    """
    shutil.copyfile(source_path, output_path)
    with Signature(output_path) as signature:
        options = QrCodeSearchOptions()
        options.all_pages = True
        access_codes = [qr for qr in signature.search([options]).signatures
                        if not (qr.text or "").startswith("BEGIN:VEVENT")]

        result = signature.delete(access_codes)
        print(f"Ticket: {len(result.succeeded)} access code(s) removed, {len(result.failed)} failed -> {output_path}")
        return len(result.succeeded)


def remove_all_qr_codes(source_path: str, output_path: str) -> int:
    """
    Removes every QR code that GroupDocs.Signature added to a document - here the verification code on both
    pages of a revoked certificate.

    Remarks:
        delete(SignatureType.QR_CODE) needs no search first: it removes the QR-code signatures on all pages in one
        call. Only codes that were added with sign() are removed. The returned DeleteResult lists each removed code
        with its page.
    """
    shutil.copyfile(source_path, output_path)
    with Signature(output_path) as signature:
        result = signature.delete(SignatureType.QR_CODE)
        for removed in result.succeeded:
            print(f"  removed QR code on page {removed.page_number}")
        print(f"Certificate: {len(result.succeeded)} QR code(s) removed, {len(result.failed)} failed -> {output_path}")
        return len(result.succeeded)


def list_qr_codes(path: str) -> int:
    """
    Prints the QR codes that are still in a document and returns how many there are.

    Remarks:
        Run it on the changed file to confirm a removal: a search with all_pages lists each remaining code with its
        page, symbology and the first line of its text.
    """
    with Signature(path) as signature:
        options = QrCodeSearchOptions()
        options.all_pages = True
        found = signature.search([options]).signatures
        print(f"{os.path.basename(path)}: {len(found)} QR code(s) left")
        for qr in found:
            first_line = (qr.text or "").split("\n")[0].strip()
            print(f"  page {qr.page_number}, {qr.encode_type.type_name}: {first_line}")
        return len(found)


def main() -> int:
    os.makedirs(RESULT, exist_ok=True)
    apply_license()

    invoice = os.path.join(DOCS, "invoice-with-payment-qr.pdf")
    ticket = os.path.join(DOCS, "event-ticket-with-qr-codes.pdf")
    certificate = os.path.join(DOCS, "certificate-with-verification-qr.pdf")

    for file in (invoice, ticket, certificate):
        if not os.path.exists(file):
            print(f"Missing input: {os.path.abspath(file)}", file=sys.stderr)
            return 1

    paid_invoice = os.path.join(RESULT, "invoice-paid-without-payment-qr.pdf")
    reissued_ticket = os.path.join(RESULT, "event-ticket-access-codes-removed.pdf")
    revoked_certificate = os.path.join(RESULT, "certificate-verification-qr-removed.pdf")

    payment_removed = remove_payment_qr_from_paid_invoice(invoice, paid_invoice)
    access_codes_removed = remove_ticket_access_codes(ticket, reissued_ticket)
    verification_codes_removed = remove_all_qr_codes(certificate, revoked_certificate)

    print()
    left_on_invoice = list_qr_codes(paid_invoice)
    left_on_ticket = list_qr_codes(reissued_ticket)
    left_on_certificate = list_qr_codes(revoked_certificate)

    ok = (payment_removed and left_on_invoice == 0
          and access_codes_removed == 2 and left_on_ticket == 1
          and verification_codes_removed == 2 and left_on_certificate == 0)
    print()
    print("All QR codes were removed as expected." if ok else "Unexpected result - check the lines above.")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
