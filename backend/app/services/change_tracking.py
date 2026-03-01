"""
Change tracking (MODULE E): snapshot karşılaştırma, SEO değişiklikleri.
"""


def diff_snapshots(old: dict | None, new: dict | None) -> list[dict]:
    """
    İki snapshot arasındaki farkları döndürür.
    @return [{"field", "old_value", "new_value", "summary"}, ...]
    """
    if not new:
        return []
    changes: list[dict] = []
    old = old or {}

    for field, label in [
        ("title", "Title"),
        ("meta_description", "Meta description"),
        ("h1", "H1"),
        ("canonical", "Canonical"),
        ("noindex", "Noindex"),
        ("status_code", "HTTP durum"),
        ("word_count", "Kelime sayısı"),
        ("internal_links_count", "Internal link sayısı"),
    ]:
        ov = old.get(field)
        nv = new.get(field)
        if ov != nv:
            summary = f"{label} değişti"
            if field == "word_count" and ov is not None and nv is not None:
                summary = f"Kelime sayısı: {ov} → {nv}"
            elif field == "canonical":
                if not nv and ov:
                    summary = "Canonical kaldırıldı"
                elif nv and not ov:
                    summary = "Canonical eklendi"
            changes.append({"field": field, "old_value": ov, "new_value": nv, "summary": summary})
    return changes
