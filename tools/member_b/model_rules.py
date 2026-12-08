"""Business rules shared by the normalized PDM and its review DDL."""
ADDRESS_FIELDS = ['address_id', 'user_id', 'recipient', 'phone', 'region', 'street', 'postal_code']
ADDRESS_STRING_FIELDS = {'recipient', 'phone', 'region', 'street', 'postal_code'}
ADDRESS_IMMUTABILITY_COMMENT = (
    'Integrated 3NF design: address strings are byte-exact and all values and '
    'ownership are immutable on UPDATE. '
    'Insert a new address row for edits. Deletion of referenced rows remains '
    'restricted by foreign keys. trg_address_immutable enforces the update rule.'
)


def address_trigger():
    equal = '\n        AND '.join(
        f'(CAST(NEW.`{c}` AS BINARY) <=> CAST(OLD.`{c}` AS BINARY))'
        if c in ADDRESS_STRING_FIELDS else f'(NEW.`{c}` <=> OLD.`{c}`)'
        for c in ADDRESS_FIELDS
    )
    return (
        'CREATE TRIGGER `trg_address_immutable` BEFORE UPDATE ON `address`\n'
        'FOR EACH ROW\nBEGIN\n'
        '    IF NOT (' + equal + ') THEN\n'
        "        SIGNAL SQLSTATE '45000'\n"
        "            SET MESSAGE_TEXT = 'Address rows are immutable; insert a new address.';\n"
        '    END IF;\nEND'
    )
