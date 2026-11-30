"""Colour Index pigment codes, such as "PW6, PB29", as listed for a paint.

A paint's codes are stored in one canonical form: each code spelled the same way,
no duplicates, sorted, joined with SEPARATOR. Two paints therefore contain the
same pigments exactly when their stored strings are equal, so finding
equivalent paints is a plain equality lookup.

The order a brand lists its codes in carries no meaning (Winsor & Newton, for
one, sorts them alphabetically), so sorting loses nothing.

Nothing here touches the database or the admin, so the public site can reuse it.
"""
import re

SEPARATOR = ', '

# A code is P (synthetic) or N (natural), a hue group, and a number with an
# optional variant: PW6, PBr7, PBk31, PR48:2, NR9. Spaces inside a code are
# tolerated ("PV 3"), since brands' own tables contain them.
_CODE = re.compile(r'([PN])\s*(BR|BK|[A-Z])\s*(\d+)(?::(\d+))?', re.IGNORECASE)
# What may sit between codes.
_SEPARATORS = re.compile(r'[\s,;/+&]*')


def _canonical(match):
    prefix, group, number, variant = match.groups()
    group = group.capitalize() if len(group) == 2 else group.upper()
    code = f'{prefix.upper()}{group}{int(number)}'
    if variant is not None:
        code += f':{int(variant)}'
    # -1 for no variant, so PR48 and PR48:0 stay distinct and PR48 sorts first.
    sort_key = (prefix.upper(), group, int(number), -1 if variant is None else int(variant))
    return sort_key, code


def parse_pigment_codes(text):
    """The distinct codes in `text`, canonically spelled and sorted.

    Codes may be separated by commas, semicolons, slashes, plus signs, ampersands
    or spaces. Raises ValueError naming any text that isn't a pigment code.
    """
    text = text or ''
    leftovers = [piece.strip() for piece in _CODE.split(text)[::5]]
    unknown = [piece for piece in leftovers if not _SEPARATORS.fullmatch(piece)]
    if unknown:
        raise ValueError(
            'Not a Colour Index pigment code: '
            + ', '.join(f'"{piece.strip(" ,;/+&")}"' for piece in unknown)
            + '. Use codes like PW6 or PBr7, separated by commas.'
        )
    codes = dict(_canonical(match) for match in _CODE.finditer(text))
    return [codes[key] for key in sorted(codes)]


def normalize_pigment_codes(text):
    """`text` in the stored form, e.g. "py3,PW6 pg7" -> "PG7, PW6, PY3"."""
    return SEPARATOR.join(parse_pigment_codes(text))
