import re


# Sensitive information detection rules

SENSITIVE_PATTERNS = {

    "Password": (
        r"\b(?:password|passwd|passcode|pwd)"
        r"\s*(?:is\s+|[:=]\s*)\S+"
    ),

    "OTP": (
        r"\b(?:otp|verification code|one.time password)"
        r"\s*(?:is\s+|[:=]\s*)?\d{4,8}\b"
    ),

    "PIN": (
        r"\b(?:pin|atm pin|upi pin)"
        r"\s*(?:is\s+|[:=]\s*)?\d{4,6}\b"
    ),

    "Card Number": (
        r"(?<!\w)(?:\d[ -]?){12,18}\d(?!\w)"
    ),

    "CVV": (
        r"\b(?:cvv|cvc|security code)"
        r"\s*(?:is\s+|[:=]\s*)?\d{3,4}\b"
    ),

    "API Key or Access Token": (
        r"\b(?:api[_ -]?key|access[_ -]?token|"
        r"secret[_ -]?key)"
        r"\s*(?:is\s+|[:=]\s*)[^\s,;]+"
    ),

    "Bearer Token": (
        r"\bbearer\s+[A-Za-z0-9._~+/=-]{10,}"
    ),

    "Aadhaar Number": (
        r"(?<!\w)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\w)"
    ),

    "PAN Number": (
        r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"
    )
}


# Detect sensitive information

def detect_sensitive_data(message):

    if not isinstance(message, str):

        return {
            "safe": False,
            "detected_types": [],
            "message": "Invalid message."
        }

    detected_types = []

    for data_type, pattern in SENSITIVE_PATTERNS.items():

        if re.search(
            pattern,
            message,
            flags=re.IGNORECASE
        ):

            detected_types.append(data_type)

    return {

        "safe": not bool(detected_types),

        "detected_types": detected_types,

        "message": (
            "Sensitive information detected."
            if detected_types
            else "No sensitive information detected."
        )
    }


# Replace sensitive information

def redact_sensitive_data(message):

    if not isinstance(message, str):

        return ""

    sanitized_message = message

    for data_type, pattern in SENSITIVE_PATTERNS.items():

        sanitized_message = re.sub(

            pattern,

            f"[REDACTED {data_type.upper()}]",

            sanitized_message,

            flags=re.IGNORECASE
        )

    return sanitized_message


# Validate customer message before processing

def validate_customer_message(message):

    if not isinstance(message, str):

        return {
            "allowed": False,
            "detected_types": [],
            "response": "Please enter a valid message."
        }

    message = message.strip()

    if not message:

        return {
            "allowed": False,
            "detected_types": [],
            "response": "Please enter your support question."
        }

    if len(message) > 2000:

        return {
            "allowed": False,
            "detected_types": [],
            "response": (
                "Your message must not exceed "
                "2000 characters."
            )
        }

    detection = detect_sensitive_data(message)

    if not detection["safe"]:

        return {

            "allowed": False,

            "detected_types":
                detection["detected_types"],

            "response": (
                "For your security, please do not share "
                "passwords, OTPs, PINs, card details, "
                "identity numbers or secret keys. "
                "Remove the sensitive information "
                "and submit your question again."
            )
        }

    return {

        "allowed": True,

        "detected_types": [],

        "response": ""
    }