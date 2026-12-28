# Re-export the installed Deal decorators without executable adapter functions.
"""Use Deal directly; the adjacent stub supplies the typed predicate API."""

from typing import cast

import deal

ensure = cast(object, deal.ensure)
has = deal.has
pre = cast(object, deal.pre)
raises = deal.raises
reason = cast(object, deal.reason)

__all__ = ["ensure", "has", "pre", "raises", "reason"]
