# Yaadscape Site Audit Report

Generated: 2026-08-25T16:06:32.911Z

## Summary

- Valid product pages: **1030**
- Customer-facing categories: **11**
- Product pages updated: **1030**
- HTML pages checked: **1060**
- Broken internal links remaining: **0**
- Uncategorized products: **0**
- Ambiguous category assignments: **0**
- Duplicate canonical groups: **0**
- Duplicate product title-tag groups: **0**
- Duplicate product meta-description groups: **0**
- Duplicate source-title groups: **4**
- Product pages without a main image: **0**
- Pages exposing visible SKU/ASIN labels: **0**
- Pages containing template/sample Amazon or Adidas rows: **0**
- Product pages with verified double-encoding sequences remaining: **0**
- Product pages with valid Product JSON-LD: **1030**
- Product pages with valid BreadcrumbList JSON-LD: **1030**
- Product pages with exactly four related products: **1030**
- Blog articles / blog index pages: **11 / 1**
- Blog articles with valid BlogPosting / BreadcrumbList JSON-LD: **11 / 11**
- Blog articles with exactly one H1: **11**
- Duplicate blog title-tag / meta-description groups: **0 / 0**
- Blog JSON-LD parse errors: **0**
- Product JSON-LD parse errors: **0**
- Product pages with an external Amazon Offer: **1030**
- Product pages meeting the name + priced Offer Product-snippet baseline: **1030**
- Product Offers with a positive price / INR currency: **1030 / 1030**
- Product pages with schema category / mainEntityOfPage / Amazon sameAs: **1030 / 1030 / 1030**
- Product Offers declaring seller / availability: **0 / 0**
- Product pages declaring aggregateRating / review: **0 / 0**
- Product Offers declaring shippingDetails / hasMerchantReturnPolicy: **0 / 0**
- Sitemap URLs: **1056** (expected 1056)
- Duplicate sitemap URLs / missing sitemap targets: **0 / 0**

## Issues found and fixed

- Replaced malformed Amazon browse-node categories with a customer-facing Yaadscape taxonomy.
- Fixed the broken site-wide `/products/` header target on all product pages and removed stale sample-product links from browsing pages.
- Rebuilt the homepage and all-products page from the 1030 actual product pages, excluding stale sample data.
- Replaced unrelated neighbour-based recommendations with category-first, theme-scored related products.
- Added linked breadcrumbs, category links, mobile navigation and a consistent footer to every product page.
- Centralized styling and interaction logic in shared CSS and JavaScript assets.
- Added unique canonical URLs, controlled SEO titles, meta descriptions, Open Graph metadata, Product JSON-LD and BreadcrumbList JSON-LD.
- Added a reusable static blog index and article template with BlogPosting and BreadcrumbList JSON-LD, contextual product links and shared navigation.
- Aligned Product JSON-LD with the product-snippet model for an external-checkout catalogue: retained Amazon-linked price Offers, added product identity/category context, and avoided unsupported merchant, stock, rating, review, shipping and returns claims.
- Removed meaningless single-dot bullet rows and stripped duplicate checkmark glyphs while preserving product copy.
- Replaced stale category pages with noindex redirects to the new category directory instead of deleting them.

## Duplicate source titles

- 2 listings: yaadscape autumn forest wall art frame 12x18 inch | scenic fall leaves nature painting hd print | black fiber frame with gloss lamination | modern woodland wall decor for living room bedroom office (yaadscape-autumn-forest-wall-art-frame-12x18-inch-scenic-fall-leaves-nat-b0h2bh3mpx.html, yaadscape-autumn-forest-wall-art-frame-12x18-inch-scenic-fall-leaves-nat-b0h32shxyw.html)
- 2 listings: yaadscape foodie fables dining room quote frame set – set of 6 – 12 in x 12 in each – funny square wall art for food lovers (yaadscape-foodie-fables-dining-room-quote-frame-set-set-of-6-12-in-x-12-b0fbxv54ms.html, yaadscape-foodie-fables-dining-room-quote-frame-set-set-of-6-12-in-x-12-b0fby7ct5w.html)
- 2 listings: yaadscape hamilton raise a glass to freedom quotes 9.25 by 12.8 in black fiber frame | iconic broadway wall art for patriotic home deco (yaadscape-hamilton-raise-a-glass-to-freedom-quotes-9-25-by-12-8-in-black-b0fhf96mys.html, yaadscape-hamilton-raise-a-glass-to-freedom-quotes-9-25-by-12-8-in-black-b0fhm4hykl.html)
- 2 listings: yaadscape naruto series iconic quotes 4-piece photo frame – 12 in x 12 inch each | anime motivational & inspirational wall art collection (yaadscape-naruto-series-iconic-quotes-4-piece-photo-frame-12-in-x-12-inc-b0fgqq889v.html, yaadscape-naruto-series-iconic-quotes-4-piece-photo-frame-12-in-x-12-inc-b0fgvqgy9w.html)

These listings retain distinct filenames and canonical URLs. Their page title suffixes are differentiated without exposing ASINs.

## Remaining broken links

- None.

## Ambiguous category assignments

- None.

## Remaining recommendations

- Product structured-data warnings for availability, aggregateRating, review, shippingDetails and hasMerchantReturnPolicy are intentionally unresolved until truthful source data exists. Yaadscape does not process checkout, fulfilment or returns; Amazon marketplace terms must not be represented as Yaadscape merchant policies.
- Confirm the production domain and Amazon brand-store destination before deployment; current canonicals use the existing `https://yaadscape.in` convention and Amazon links use existing listing URLs or a Yaadscape Amazon search.
- Consider locally optimized WebP/AVIF derivatives if image licensing and hosting allow; current catalogue images remain on their existing Amazon CDN URLs.
- Add real privacy, terms and contact pages only when approved business content is available; no placeholder legal or contact claims were invented.
