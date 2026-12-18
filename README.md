# Removing QR Codes from PDF Documents in Python

[![Product Page](https://img.shields.io/badge/Product%20Page-2865E0?style=for-the-badge&logo=appveyor&logoColor=white)](https://products.groupdocs.com/signature/python-net/)
[![Docs](https://img.shields.io/badge/Docs-2865E0?style=for-the-badge&logo=Hugo&logoColor=white)](https://docs.groupdocs.com/signature/python-net/)
[![Blog](https://img.shields.io/badge/Blog-2865E0?style=for-the-badge&logo=WordPress&logoColor=white)](https://blog.groupdocs.com/categories/groupdocs.signature-product-family/)
[![Free Support](https://img.shields.io/badge/Free%20Support-2865E0?style=for-the-badge&logo=Discourse&logoColor=white)](https://forum.groupdocs.com/c/signature/13)
[![Temporary License](https://img.shields.io/badge/Temporary%20License-2865E0?style=for-the-badge&logo=rocket&logoColor=white)](https://purchase.groupdocs.com/temp-license/100124)

## Introduction

QR code removal is a GroupDocs.Signature capability for Python via .NET that deletes codes the
library can find in a document, either one at a time after a search or all at once by signature
type. This repository covers the three cases a document service actually meets: one named code
has to go, several have to go while one survives, and nothing should be left.

The inputs are the outputs of the companion sample that adds the codes, so the two form a round
trip: a paid invoice loses its payment code, a re-issued ticket loses its access codes and keeps
its calendar entry, a revoked certificate loses its verification link on both pages.

Run with `groupdocs-signature-net` 26.12.0 on Python 3.5-3.14 (the package's range; tested on
3.13). All names, numbers and addresses in the inputs are fictional.

## Use Case Scenarios

Archiving: an invoice that has been paid keeps its layout, and the archived copy should no longer
show the payment code. Re-issue: a ticket is replaced and the archived copy should no longer carry
the old entrance code, while the calendar code the customer already saved stays on it. Revocation:
a certificate is withdrawn and its verification code should no longer show on any page.

## The Problem

Removing a code is not the mirror image of adding one. Adding is a pure write; removal has to find
the right thing first, in a file that may carry several codes of several symbologies, and it has
to leave everything else untouched.

The tempting alternative - produce the document again without the code - stops working as soon as
the file has been issued. A sent invoice or an issued certificate is the record. Re-rendering
gives a different file with a new timestamp, loses whatever was added after generation, and
assumes the source is still available.

### Common Challenges

Identifying the right code when the page holds three. Keeping one while removing its neighbours.
Knowing whether a code is even removable - a QR code printed into the page by the document's
producer is page content, not a signature. And not changing the original while doing it.

## The Solution

`Signature.delete` takes one signature, a list of signatures, a signature type or a list of types,
an id or a list of ids; this sample uses the first three. The search returns objects carrying
`page_number`, `encode_type` and `text`, so the filter can be written against the payload rather
than against coordinates.

One behaviour governs the whole API and is easy to miss:

```python
shutil.copyfile(source_path, output_path)
with Signature(output_path) as signature:
```

`delete()` writes into the document that is open, and there is no output-path argument. Open the
original and the original is what changes. Both lines appear in every method of this sample that
deletes; `list_qr_codes` only reads.

## Implementation Workflow

1. Copy the source to the output path and open the copy.
2. Search with `QrCodeSearchOptions(all_pages=True)` when a filter is needed.
3. Delete one signature, a filtered list, or a whole signature type.
4. Search the written file again and count what is left.

## Requirements

- **Python 3.5-3.14** with pip (the package's range; tested on 3.13)
- **Package** - `groupdocs-signature-net` 26.12.0, the only entry in `requirements.txt`
- **Documents** - PDFs that already carry QR codes added through the library
- **Licence** - optional; evaluation mode accepts documents of up to 2 pages

## Project Structure

```
remove-qr-codes-from-pdf-python/
|
├── remove_qr_codes_from_pdf_demo.py            four methods plus main()
├── requirements.txt                            groupdocs-signature-net 26.12.0
├── LICENSE                                     MIT License
├── .gitignore                                  keeps Result/ and *.lic out of git
├── .gitattributes                              PDFs and images as binary
└── documents/
    ├── invoice-with-payment-qr.pdf             one EPC payment code
    ├── event-ticket-with-qr-codes.pdf          entrance QR, calendar QR, Aztec stub
    └── certificate-with-verification-qr.pdf    two pages, one code each
```

Outputs are written to `Result/`, which is gitignored because every run rewrites it.

## Practical Examples

### Use Case: a paid invoice loses its payment code

```python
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
```

The payment code is found by its payload: an EPC block always starts with the service tag `BCD`.
That identifier keeps working when the layout changes, which a coordinate check does not.
`delete()` with one signature returns a bool, and `None` from `next()` is a normal outcome for
an invoice that was archived once already.

### Use Case: a re-issued ticket keeps its calendar entry

```python
access_codes = [qr for qr in signature.search([options]).signatures
                if not (qr.text or "").startswith("BEGIN:VEVENT")]

result = signature.delete(access_codes)
print(f"Ticket: {len(result.succeeded)} access code(s) removed, {len(result.failed)} failed -> {output_path}")
```

A list comprehension expresses the rule directly: everything that is not the calendar payload is
an access code. Written as an exclusion, it still holds when a later ticket gains another access
code. One search covers QR and Aztec together, so the stub needs no second pass.

`delete()` with a list returns a result whose `succeeded` and `failed` are both lists - reading
only the first turns a partial removal into a silent pass.

### Use Case: a revoked certificate, every page

```python
result = signature.delete(SignatureType.QR_CODE)
for removed in result.succeeded:
    print(f"  removed QR code on page {removed.page_number}")
```

No search, no filter, all pages at once. Note the enum spelling: `SignatureType.QR_CODE`, upper
case with an underscore, where the C# API has `SignatureType.QrCode`.

### Use Case: prove the file is clean

```python
found = signature.search([options]).signatures
print(f"{os.path.basename(path)}: {len(found)} QR code(s) left")
for qr in found:
    first_line = (qr.text or "").split("\n")[0].strip()
    print(f"  page {qr.page_number}, {qr.encode_type.type_name}: {first_line}")
```

`main()` checks the return values and the counts left: zero codes on the invoice, exactly one on
the ticket, zero on the certificate. Printing one payload line keeps the log readable, because
EPC and calendar payloads are both multi-line.

## What can this not remove?

Anything that is not a signature. Only codes added through the library's own `sign()` are
removable. A code that is part of the page artwork (a report writer, a label template, a scan) was
never added as a signature. A default search can still return it, with no signature id.

Set `skip_external = True` on the search options to search only the codes GroupDocs.Signature added.
`delete()` does not remove such a code: a list delete reports it in `failed`, and a delete by type
skips it without reporting it. If a search with `skip_external = True` comes back empty on a
document that visibly carries a code, the code is page content.

Removal is not redaction. In a PDF, `delete()` appends the change as an incremental update, so the
earlier revision - removed code included - is still inside the file and can be recovered from it.
Use removal to change what the page shows and what a search returns, not to erase data.

## Benefits

The record keeps its identity. Removing one signature appends a small update to the file and
leaves the rest of the content as it was (with a licence; in evaluation mode every changed file
also gets an evaluation text), which is what an archived document needs - no re-render, no
dependency on the original source being available.

The filters are readable. A payload prefix is a stable identifier, and Python's comprehension
syntax makes "everything except the calendar code" a single line that reviewers can check at a
glance.

The result is verifiable. The same search that drives the filter also proves the outcome, which is
why I kept the listing method in the pipeline rather than in a test: the count is the only
statement about the document itself.

## Related Use Cases and Resources

* **Adding the Same Codes in Python** - the companion sample these documents come from:
  [Read the article](https://docs.groupdocs.com/signature/python-net/use-cases/qr-codes-on-pdf-invoices-tickets-payments/)

* **How to Remove QR Codes from PDF Documents in Python - 4 Tutorials** - the step-by-step guide:
  [Read the article](https://docs.groupdocs.com/signature/python-net/use-cases/remove-qr-codes-from-pdf/)

* **Removing QR Codes from PDFs in Python: A Quick Start** - the same build in article form:
  [Read the article](https://blog.groupdocs.com/signature/remove-qr-codes-from-pdf-python-net/)

* **Delete QR Code Signatures from Documents** - the delete API reference for Python:
  [Read the article](https://docs.groupdocs.com/signature/python-net/delete-qr-code-signatures-from-documents/)

* **Search for QR Code e-Signatures** - the search the filters are built on:
  [Read the article](https://docs.groupdocs.com/signature/python-net/search-for-qr-code-e-signatures/)

## Keywords

`remove qr code pdf python`, `delete qr code python`, `groupdocs signature`, `signaturetype.qr_code`,
`deleteresult`, `epc payment code`, `paid invoice archive`, `revoked certificate`,
`reissued ticket`, `delete signature by payload`, `qr code search`, `aztec code`,
`keep calendar code`, `python via .net`, `signature removal`, `document archive`, `all_pages`,
`page_number`, `encode_type`, `pdf cleanup`

## Support

For technical support, visit:
- [Free Support Forum](https://forum.groupdocs.com/c/signature/13)
- [Product Documentation](https://docs.groupdocs.com/signature/python-net/)
- [API Reference](https://reference.groupdocs.com/signature/python-net/)
- [Get Temporary License](https://purchase.groupdocs.com/temp-license/100124)
