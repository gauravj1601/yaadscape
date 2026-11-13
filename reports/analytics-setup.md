# Yaadscape Analytics Setup

## Implementation status

- Google Tag Manager container: `GTM-NCNRZN24`
- Installation method: Google's current head-only web-container installation
- Pages covered: every canonical homepage, product, category, blog and catalogue-pagination page
- Existing GA4 measurement ID found in the repository: **None**
- Existing GTM or `gtag.js` installation found before this change: **None**
- Sale or purchase events implemented: **None**

The shared generator in `tools/build-site.mjs` owns the installation. Generated pages load the container once and initialize `window.dataLayer` once. The static event listener is stored in `/assets/js/analytics.js`.

Google's current manual installation guidance places the web-container code as high in `<head>` as possible. The older head-plus-noscript installation remains supported by Google, but this site uses the current head-only form: <https://support.google.com/tagmanager/answer/14847097>.

## Page context available in the data layer

Every canonical page pushes non-sensitive context before the GTM container loads:

| Page | Data-layer fields |
|---|---|
| Homepage | `page_type: home` |
| Product | `page_type: product`, `product_id`, `product_name`, `product_category` |
| Category | `page_type: category`, `page_category` |
| Category index | `page_type: category_index` |
| Blog article | `page_type: blog_article`, `article_title`, `article_collection` |
| Blog index | `page_type: blog_index` |
| Catalogue pagination | `page_type: catalog`, `catalog_page` |

No customer names, email addresses, order information or other personally identifiable information are pushed.

## Events

### Page views

Configure one Google tag in GTM with the real GA4 destination ID. Its normal page-view behavior will measure visits to the homepage, products, categories, blogs and pagination pages. Do not add a second hard-coded `gtag.js` installation to the HTML.

### Standard outbound clicks

Enable GA4 Enhanced Measurement and keep **Outbound clicks** enabled. GA4 will then produce the standard `click` event for links leaving `yaadscape.in`, including generic Amazon-store links. Google documents this as configuration in the web data stream rather than additional page code: <https://support.google.com/analytics/answer/13566436>.

Do not add `amazon.in` to cross-domain measurement. Yaadscape does not control Amazon's domain, and cross-domain configuration would suppress the normal outbound classification.

### Product-specific Amazon clicks

The product-page **View & Buy on Amazon** link pushes one data-layer event:

```text
amazon_product_click
```

Parameters:

| Parameter | Meaning |
|---|---|
| `product_id` | Existing product ASIN/internal product identifier |
| `product_name` | Product title from the catalogue |
| `product_category` | Approved Yaadscape category |
| `destination_url` | Actual Amazon destination clicked |
| `source_page_url` | Yaadscape page where the click occurred |

This custom event is intentionally limited to product-specific CTAs. Generic header, footer and homepage Amazon links remain covered by Enhanced Measurement's standard outbound `click` event.

An Amazon click is **not** a purchase, transaction, conversion value or confirmed sale. No `purchase` event is generated.

## Manual GA4 configuration in GTM

No GA4 measurement ID was found, so the following steps require an authorized user with access to the correct GA4 property and GTM container.

### 1. Create or select the GA4 web stream

1. In GA4, select the Yaadscape property or create the approved property.
2. Create/select the web stream for `https://yaadscape.in`.
3. Copy its real Google tag ID, normally beginning with `G-`.
4. Do not substitute the GTM container ID for the GA4 tag ID.

### 2. Configure the Google tag in GTM

1. Open container `GTM-NCNRZN24`.
2. Create a **Google tag** using the real `G-...` tag ID.
3. Use **Initialization – All Pages** as its trigger so the Google tag loads before event tags.
4. Keep one Google tag only unless a documented multi-destination requirement exists.
5. Save, preview and test before publishing.

Google's current GTM instructions for adding a Google tag are at <https://support.google.com/tagmanager/answer/14842872>.

### 3. Enable Enhanced Measurement

In GA4: **Admin → Data streams → Yaadscape web stream → Enhanced measurement**.

Keep Page views and Outbound clicks enabled. Review the other Enhanced Measurement options according to Yaadscape's measurement and privacy requirements.

### 4. Configure the custom product-click event

Create Data Layer Variables using Data Layer Variable Version 2:

- `DLV - product_id` → `product_id`
- `DLV - product_name` → `product_name`
- `DLV - product_category` → `product_category`
- `DLV - destination_url` → `destination_url`
- `DLV - source_page_url` → `source_page_url`

Create a **Custom Event** trigger:

- Event name: `amazon_product_click`
- Trigger condition: All Custom Events matching that exact event name

Create one GA4 event tag connected to the same Google tag:

- Event name: `amazon_product_click`
- Add the five parameters above using their corresponding variables
- Trigger: the `amazon_product_click` custom-event trigger

Do not create a second click-listener tag for the product CTA. The site already pushes the custom event, and an additional GTM link-click trigger would double-count it.

### 5. Optional custom dimensions

To use custom parameters directly in standard GA4 reports or Explorations, register event-scoped custom dimensions for the fields that the reporting team needs, particularly:

- `product_id`
- `product_name`
- `product_category`
- `destination_url`
- `source_page_url`
- `page_type`
- `page_category`
- `article_collection`

Registration is not required for collection, but it is required for convenient use in many GA4 reports.

## Testing with Tag Assistant

1. Deploy the site changes to a test or production-accessible URL.
2. In GTM, click **Preview**.
3. Enter the Yaadscape URL and connect Tag Assistant.
4. Confirm container `GTM-NCNRZN24` connects once on each tested page.
5. Test at least the homepage, one category, one product, one blog article and one catalogue pagination page.
6. Confirm the Google tag fires once on Initialization/All Pages.
7. On a product page, click **View & Buy on Amazon**.
8. Confirm one `amazon_product_click` data-layer event with the correct product and URL values.
9. Confirm the GA4 event tag fires once for that event.
10. Confirm generic Amazon-store links produce the standard Enhanced Measurement `click` event and do not produce `amazon_product_click`.

## Confirming events in GA4 DebugView

1. Keep the GTM Preview session connected.
2. Open GA4 **Admin → DebugView** for the correct property.
3. Navigate through representative Yaadscape pages.
4. Confirm `page_view` events show the expected page locations.
5. Click one product Amazon CTA and confirm one `amazon_product_click` event.
6. Open the event and verify `product_id`, `product_name`, `product_category`, `destination_url` and `source_page_url`.
7. Confirm no `purchase` event is emitted from an Amazon click.

DebugView may take a short time to display events. Production reports can take longer.

## Reporting Amazon outbound clicks

For general Amazon traffic, create a GA4 Exploration using:

- Event name = `click`
- Outbound = true
- Link domain containing `amazon.in`
- Link URL
- Event count

For product-specific intent, use:

- Event name = `amazon_product_click`
- Product ID
- Product name
- Product category
- Destination URL
- Source page URL
- Event count

These reports measure outbound interest, not revenue. Confirmed Amazon orders and sales must come from legitimate Amazon Seller Central, Amazon Associates or another approved attribution/reporting source. Do not infer a sale from a click.

## Privacy and consent review

The implementation does not itself add a consent banner or set Consent Mode defaults. Before publishing analytics tags, Yaadscape should confirm its privacy notice, consent requirements and applicable regional settings with the responsible business/legal owner. If Consent Mode is required, configure it through Google's supported consent APIs or an approved consent-management platform before analytics tags fire; do not implement consent with an arbitrary Custom HTML tag.

## Deployment readiness

The site files are technically ready to deploy. Analytics data will not reach GA4 until the real GA4 destination is added to GTM, the custom event tag is configured, the container is tested, and the GTM workspace is published.
