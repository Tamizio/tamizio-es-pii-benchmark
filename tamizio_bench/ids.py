"""Spanish identifier generators and validators (all synthetic, all checksum-valid)."""
import random
import string

DNI_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"


def dni_letter(num: int) -> str:
    return DNI_LETTERS[num % 23]


def gen_dni(rng: random.Random) -> str:
    n = rng.randint(1_000_000, 99_999_999)
    return f"{n:08d}{dni_letter(n)}"


def gen_nie(rng: random.Random) -> str:
    p = rng.choice("XYZ")
    n = rng.randint(0, 9_999_999)
    return f"{p}{n:07d}{dni_letter(int(str('XYZ'.index(p)) + f'{n:07d}'))}"


def valid_dni(s: str) -> bool:
    s = "".join(c for c in s.upper() if c.isalnum())
    if len(s) != 9:
        return False
    if s[0] in "XYZ":
        s = str("XYZ".index(s[0])) + s[1:]
    return s[:8].isdigit() and dni_letter(int(s[:8])) == s[8]


def _ccc_dc(digits: str) -> str:
    w = [1, 2, 4, 8, 5, 10, 9, 7, 3, 6]
    d = 11 - sum(int(c) * wi for c, wi in zip(digits.rjust(10, "0"), w)) % 11
    return {10: "1", 11: "0"}.get(d, str(d))


def gen_iban(rng: random.Random) -> str:
    entity = rng.choice(["2100", "0049", "0182", "0081", "2080", "0128", "1465", "0075", "3058", "2038", "0487", "0239"])
    office = f"{rng.randint(0, 9999):04d}"
    account = "".join(rng.choice(string.digits) for _ in range(10))
    ccc = entity + office + _ccc_dc("00" + entity + office) + _ccc_dc(account) + account
    num = int(ccc + "142800")  # E=14, S=28, check 00
    check = 98 - num % 97
    return f"ES{check:02d}{ccc}"


def valid_iban(s: str) -> bool:
    s = "".join(c for c in s.upper() if c.isalnum())
    if len(s) < 15:
        return False
    r = s[4:] + s[:4]
    return int("".join(str(int(c, 36)) for c in r)) % 97 == 1


def gen_nss(rng: random.Random) -> str:
    """Spanish social security number: PP NNNNNNNN DD, DD = (PP*10^8 + N) mod 97."""
    prov = rng.randint(1, 52)
    n = rng.randint(10_000_000, 99_999_999)
    dd = (prov * 10**8 + n) % 97
    return f"{prov:02d}{n:08d}{dd:02d}"


def valid_nss(s: str) -> bool:
    s = "".join(c for c in s if c.isdigit())
    if len(s) != 12:
        return False
    prov, n, dd = int(s[:2]), int(s[2:10]), int(s[10:])
    base = prov * 10**8 + n if n >= 10**7 else prov * 10**7 + n
    return base % 97 == dd


def _luhn_ok(digits: str) -> bool:
    tot = 0
    for i, c in enumerate(reversed(digits)):
        d = int(c)
        if i % 2:
            d *= 2
            if d > 9:
                d -= 9
        tot += d
    return tot % 10 == 0


def gen_card(rng: random.Random) -> str:
    prefix = rng.choice(["4", "4", "51", "52", "53", "54", "55", "2221"])
    body = prefix + "".join(rng.choice(string.digits) for _ in range(15 - len(prefix)))
    for d in string.digits:
        if _luhn_ok(body + d):
            return body + d
    raise AssertionError


def valid_card(s: str) -> bool:
    s = "".join(c for c in s if c.isdigit())
    return 13 <= len(s) <= 19 and _luhn_ok(s)


def gen_company_cif(rng: random.Random) -> str:
    """Company tax ID (CIF), used as a hard negative: it identifies a company, not a person."""
    letter = rng.choice("ABG")
    n = f"{rng.randint(0, 9_999_999):07d}"
    a = sum(int(n[i]) for i in (1, 3, 5))
    b = sum(sum(divmod(int(n[i]) * 2, 10)) for i in (0, 2, 4, 6))
    c = (10 - (a + b) % 10) % 10
    return f"{letter}{n}{c}"
