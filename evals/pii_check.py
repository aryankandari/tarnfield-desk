"""How much personal detail is hidden in text the script was not tuned on. Free: no model is called.

    python -m evals.pii_check

These made-up examples were written after the script was finished. Don't tune the script on them. If you
do, write new ones, or the number stops meaning anything.
"""
from app.domain import Hider

NAMES = [  # text, and the part that must not get through
    ("The fire was reported by night guard Samuel Osei at 2 am.", "Osei"), ("Forklift struck contractor Elena Petrova near bay 4.", "Petrova"),
    ("Settlement paid to Grace Liu and her husband.", "Liu"), ("Our insured, run by brothers Tom and Eric Lindqvist, has expanded.", "Lindqvist"),
    ("A customer, Rajesh Iyer, slipped by the entrance.", "Iyer"), ("Please send the quote to Hannah in our Toledo office.", "Hannah"),
    ("The plant manager is Carlos Mendes.", "Mendes"), ("Mrs Abernathy tripped on a loose cable.", "Abernathy"), ("Burn injury, Kofi Mensah, line cook", "Mensah"),
    ("Theft by former employee Derek Stone.", "Stone"), ("I have known Fatima Al-Sayed for years and vouch for her.", "Sayed"), ("Spoke to Bill on Friday about the roof.", "Bill"),
    ("Water leak above the office of Ingrid Solberg.", "Solberg"), ("Claim closed after Nguyen Thi Lan withdrew.", "Nguyen"), ("Yours,\nOliver Grant\nOrchard Risk", "Grant"),
    ("Site visit arranged with Paulo Ferreira, 9 January.", "Ferreira"), ("The policy is in the name of Ruth Ellison.", "Ellison"), ("Back strain - Mikhail Volkov - 12 days lost", "Volkov"),
    ("Attached is a statement from Ms. Yusuf.", "Yusuf"), ("Chidi asked whether flood is covered.", "Chidi")]
OTHER = [
    ("Reach me at o.grant@orchard.example or my mobile.", "o.grant"), ("My direct line is (419) 555-0163.", "0163"), ("Mobile: 419 555 0199", "0199"), ("Her SSN is 987-65-4320.", "4320"),
    ("FEIN: 34-1234567", "1234567"), ("Wire to account no. 9988776655", "9988776655"), ("He was born on July 9, 1982.", "1982"), ("She lives at 118 Maple Avenue.", "Maple"),
    ("Claimant, aged 61, was treated on site.", "61"), ("The driver had epilepsy.", "epilepsy"), ("Visa 4000 0000 0000 0002", "0002"), ("Profile: www.orchard.example/oliver", "oliver")]
KEEP = ["Kitchen fire", "Visitor injury", "Spoiled stock after power failure", "Wind damage to roof", "Machine shop", "Food distribution", "Columbus, OH", "$38,000,000", "16400000", "August 19, 2022",
        "Property and general liability", "Customer property damaged"]


def check(examples):
    missed = [text for text, secret in examples if secret in Hider([text]).hide(text)]
    return len(examples) - len(missed), missed


if __name__ == "__main__":
    for title, examples in (("Names", NAMES), ("Other details", OTHER)):
        hidden, missed = check(examples)
        print(f"{title}: {hidden} of {len(examples)} hidden")
        for text in missed:
            print("  missed:", text.replace("\n", " / "))
    changed = [text for text in KEEP if Hider([text]).hide(text) != text]
    print(f"Ordinary facts left alone: {len(KEEP) - len(changed)} of {len(KEEP)}", changed or "")
