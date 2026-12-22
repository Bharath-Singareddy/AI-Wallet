"""Local, deterministic receipt privacy and parsing. No network access."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

MAX_TEXT = 30000

def checked_text(text):
    if not isinstance(text,str) or not text.strip() or len(text)>MAX_TEXT:
        raise ValueError('Enter receipt text (1–30,000 characters).')
    return text

# Whole lines explicitly labelled as payment/customer identifiers, not totals.
PRIVATE_LINE = re.compile(
    r'^\s*(?:(?:credit|debit|payment|card)\s*(?:card\s*)?(?:number|no\.?|#|ending|last\s*4)|'
    r'(?:visa|mastercard|amex|discover)\s*[:#]?\s*[xX*•\d ]{4,}|'
    r'(?:auth(?:orization)?|approval|reference|transaction|terminal|trace|customer|loyalty|member|rewards|account|order)\s*(?:code|number|no\.?|id|#|:)\s*|'
    r'(?:api\s*key|password|access\s*token|secret)\s*[:=]|(?:cvv|cvc|pin)\s*[:=])',re.I)
CARD = re.compile(r'(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)')
MASKED_CARD = re.compile(r'(?<!\w)(?:[xX*•][ -]?){4,}\d{4}(?!\d)')
EMAIL = re.compile(r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b',re.I)
URL = re.compile(r'\b(?:https?://|www\.)\S+',re.I)
PHONE = re.compile(r'(?<!\d)(?:\+1[ .-]?)?(?:\(\d{3}\)[ .-]?|\d{3}[ .-])\d{3}[ .-]\d{4}(?!\d)')
PRIVATE_NEXT = re.compile(r'^\s*[\w*•-]{5,}(?:[ -][\w*•-]{2,}){0,3}\s*$')
REDACTED = '[REDACTED]'

def redact_receipt(text):
    text=checked_text(text)
    out=[]; count=0; hide_next=False
    for line in text.splitlines():
        if hide_next:
            hide_next=False
            # Redact standalone identifier-like data after an empty label,
            # but do not eat a clearly labelled price or next ordinary item.
            if PRIVATE_NEXT.fullmatch(line) and re.search(r'\d',line) and not re.search(r'\b(?:TOTAL|TAX|SUBTOTAL|PRICE|DUE)\b',line,re.I):
                out.append(REDACTED);count+=1;continue
        match=PRIVATE_LINE.match(line)
        if match:
            hide_next=not line[match.end():].strip(' :#-')
            out.append(REDACTED);count+=1;continue
        for pattern in (CARD,MASKED_CARD,EMAIL,URL,PHONE):
            line,n=pattern.subn(REDACTED,line);count+=n
        out.append(line)
    return {'text':'\n'.join(out),'redactions':count}

MONEY_END=re.compile(r'(?<![\w.,])(?:USD\s*|EUR\s*|GBP\s*|CAD\s*|AUD\s*|INR\s*|[$€£₹]\s*)?(-?\d{1,3}(?:,\d{3})*\.\d{2}|-?\d+\.\d{2})\s*$',re.I)
TOTAL_LABEL=re.compile(r'^\s*(?:grand\s+total|total\s+(?:paid|due|amount)|amount\s+(?:paid|due)|balance\s+due|total)\s*[:=]?\s*$',re.I)
TAX_LABEL=re.compile(r'^\s*(?:sales\s+tax|tax|total\s+tax)\s*[:=]?\s*$',re.I)
SKIP_ITEM=re.compile(r'\b(?:subtotal|sub\s+total|tax|total|amount due|balance|change|cash|credit|debit|visa|mastercard|amex|discover|payment|tender|discount|savings?|coupon|refund|tip|gratuity|rounding|receipt|authorization|transaction|invoice|customer|loyalty|card|address|thank you|store #|terminal|phone|tel|redeemed|points)\b',re.I)
BAD_HEADER=re.compile(r'\b(?:receipt|invoice|tax|total|subtotal|welcome|thank you|copy|date|time|cashier|register|order|transaction|phone|tel|address|customer|card|payment|\d{1,6}\s+(?:street|st|road|rd|avenue|ave|drive|dr|lane|ln|way)\b)\b',re.I)

def parse_date(text):
    found=set()
    for match in re.finditer(r'(?<!\d)(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)',text):
        try: found.add(date(*map(int,match.groups())).isoformat())
        except ValueError: pass
    for match in re.finditer(r'(?<!\d)(\d{1,2})[-/](\d{1,2})[-/](20\d{2})(?!\d)',text):
        a,b,y=map(int,match.groups())
        # Do not guess the ordering of ambiguous dates.
        if a<=12 and b<=12 and a!=b: continue
        try: found.add(date(y,b,a).isoformat() if a>12 else date(y,a,b).isoformat())
        except ValueError: pass
    return next(iter(found)) if len(found)==1 else None

def parse_amount(match):
    try:
        number=Decimal(match.group(1).replace(',',''))
        return float(number) if -10000000<number<10000000 else None
    except InvalidOperation: return None

def parse_receipt(text):
    text=redact_receipt(text)['text']
    lines=[line.strip() for line in text.splitlines() if line.strip() and line.strip()!=REDACTED]
    merchant=None
    for line in lines[:6]:
        if REDACTED not in line and 2<=len(line)<=100 and re.search(r'[a-zA-Z]{2,}',line) and not BAD_HEADER.search(line) and not MONEY_END.search(line) and not re.search(r'\d',line):
            merchant=line;break
    address=None
    for line in lines[:9]:
        if line.lower().startswith('store address:') and REDACTED not in line:
            address=line.split(':',1)[1].strip() or None
            break
    currency=set(re.findall(r'\b(?:USD|CAD|AUD|EUR|GBP|INR)\b',text,re.I))
    currency={v.upper() for v in currency}
    totals=[];taxes=[];items=[]; after_summary=False
    for line in lines:
        if REDACTED in line: continue
        amt=MONEY_END.search(line)
        if not amt: continue
        value=parse_amount(amt)
        if value is None: continue
        label=line[:amt.start()].strip(' .:\t=-')
        if TOTAL_LABEL.fullmatch(label):
            if value>=0: totals.append(value)
            after_summary=True
        elif TAX_LABEL.fullmatch(label):
            if value>=0: taxes.append(value)
            after_summary=True
        elif re.match(r'^\s*(?:sub\s*total|total)\b',label,re.I):
            after_summary=True
        elif not after_summary and label and len(label)<=150 and re.search(r'[A-Za-z]',label) and not SKIP_ITEM.search(label) and not re.search(r'\b(?:\d{1,2}[/:-]\d{1,2}|20\d{2}-\d{2})',label):
            if len(items)<200:items.append({'name':label,'price':value})
    unique=lambda values: values[0] if values and len(set(values))==1 else None
    return {'merchant':merchant,'date':parse_date(text),'address':address,'currency':next(iter(currency)) if len(currency)==1 else None,
            'category':None,'total':unique(totals),'tax':unique(taxes),'items':items}
