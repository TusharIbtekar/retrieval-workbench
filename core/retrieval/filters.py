"""Metadata filter helpers for ChromaDB queries."""


def build_where_filter(
    source_file: str | None = None,
    heading: str | None = None,
    chunker: str | None = None,
    **extra: str,
) -> dict | None:
    """Build a ChromaDB `where` filter dict from named parameters.

    Returns None if no filters are specified (meaning: no filtering).

    Usage:
        where = build_where_filter(source_file="payments.md")
        results = store.search("query", where=where)
    """
    conditions = []

    if source_file is not None:
        conditions.append({"source_file": {"$eq": source_file}})
    if heading is not None:
        conditions.append({"heading": {"$eq": heading}})
    if chunker is not None:
        conditions.append({"chunker": {"$eq": chunker}})
    for key, value in extra.items():
        conditions.append({key: {"$eq": value}})

    if not conditions:
        return None
    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}
