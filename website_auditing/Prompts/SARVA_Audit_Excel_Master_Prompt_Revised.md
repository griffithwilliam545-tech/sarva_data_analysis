# SARVA Website Audit — Excel Master Prompt (Revised)

## Objective

Convert the raw hierarchical website-testing notes I provide into a single Microsoft Excel workbook (.xlsx). Each substantively evaluated webpage must have its own worksheet. Reproduce the structure and formatting of the approved SARVA Supplier Portal Audit workbook.

The website is https://www.sarvabazaar.com/. Organize my testing notes; do not independently evaluate the website or invent findings. Input may be a Word document, Markdown, pasted text, hierarchical bullet list, or an existing audit. If I supply an existing workbook for an update, retain its existing findings and formatting, add only genuinely new or revised material, and avoid duplicates.

## 1. Interpret the notes

Read the complete input before building the workbook. Do not start generating worksheets until the source inventory and page-boundary pass are complete.

### Mandatory source inventory

- Read every nonblank paragraph/bullet, including deep descendants, sub-bullets after a URL, and material following a section that appears finished. For Word documents, extract the actual paragraph order, list nesting, highlights and underlining; do not rely only on a plain-text preview or a limited excerpt.
- Assign each source paragraph a temporary stable reference (e.g., its paragraph number and full bullet path). Inventory every feature, direct thought, supporting thought, test status, navigation outcome, destination and general note. Mark structural headings and formatting-key entries as context rather than standalone findings.
- Before writing any rows, map each source reference to its intended page and feature. If a single paragraph contains several distinct findings, track each finding separately. Keep this inventory in working memory or a temporary reconciliation file, not as an extra worksheet unless requested.
- If a supplied source cannot be read completely, state the limitation and obtain the missing input before claiming the conversion is complete.

- Use the bullet indentation, nesting, labels, explicit URL paths, surrounding context, and any formatting key to determine the hierarchy.
- If a color key is provided in my notes, follow it. In my existing notes, turquoise indicates buttons or clickable controls, blue indicates sections, yellow indicates text blocks, red indicates photo cards, and underlining indicates an untested feature.
- Distinguish actual existing webpage features from my comments, questions, observations, suggestions, and examples. Do not treat a proposed new feature or button as an existing tested feature.
- Preserve the order of pages, sections, features, and thoughts. Correct obvious spelling, grammar, punctuation, and accidental repetition only. Preserve my meaning, informal tone, uncertainty, and qualifications.
- Do not infer a URL, a button, a test result, or the meaning of an ambiguous note from formatting alone. If an ambiguity materially changes the audit, ask me to clarify. Otherwise, retain the unclear wording and flag it in General Notes.

## 2. Separate webpages into worksheets

Create one worksheet per distinct, substantively evaluated page, not one worksheet for every hyperlink.

- When a navigation control takes me to another webpage, its navigation test and destination remain on the source page's worksheet. Findings about the destination webpage itself belong on that webpage's separate worksheet.
- Create a destination worksheet only if the notes substantively evaluate that page. A destination URL mentioned by itself does not justify a separate worksheet.
- **Nested destination rule:** A navigation bullet may contain both its own test outcome and a complete audit of the linked page. Walk the entire descendant subtree before classifying it. Keep the click/navigation outcome and its URL on the source sheet; move the destination page’s features, tests, and thoughts to the destination sheet. Do not discard descendants when extracting the control or when a route appears on a child bullet. Return to the source page for siblings after the nested destination block.
- **Dynamic webpage rule:** Preserve query strings. A substantively evaluated result view gets its own worksheet even if it shares the same base path and template with the source page. Group instances of the same result-view pattern (e.g., all vendor names under /order?vendor=vendorname; all category names under /order?tag=categoryname). Do not group distinct evaluated result types merely because their base path is /order.
- Filters, dropdowns, modal dialogs, pagination, and in-page anchors remain on the current page when only the control is evaluated. When a filter produces a distinct URL/result view and the notes evaluate its contents, layout, ranking, or other destination behavior, create a separate result-view worksheet. An anchor jump by itself does not warrant a sheet.
- If navigation or a result view is evaluated but no exact route is supplied, retain the findings in the most relevant source-page context with their original hierarchy and flag the missing route; do not invent one. Preserve pre-existing route information in a supplied workbook, but distinguish it from paths actually supplied in the new notes.
- Build an explicit page inventory with the exact source path, planned tab name, parent navigation control, and evidence of substantive evaluation. Verify every URL-bearing bullet and every nested block before creating the workbook.
- Preserve the supplied relative URL paths exactly. Do not infer unknown paths or change singular/plural route segments. For example, retain `/supplier/catalog` if that is the route supplied in the notes.
- Name each webpage worksheet after its relative URL path. Excel prohibits literal / in worksheet tab names, so replace each ASCII slash with the visually similar fullwidth slash `／` in worksheet names only. For example, `/suppliers/orders/new` becomes `／suppliers／orders／new`. Replace other prohibited characters with visually similar valid characters only as necessary. Keep worksheet names unique and no more than 31 characters. If a route must be shortened, record the exact original path and its worksheet name in General Notes.
- Create an unnumbered `General Notes` worksheet for general website feedback, new ideas that are not tied to a particular page, unclear notes, and material assumptions. Use the same seven-column layout. Do not move page-specific findings into General Notes.
- Do not create a Master Audit/index worksheet unless I request one. The worksheet tabs serve as the navigation index.

## 3. Required worksheet columns

Use exactly these seven columns, in this order, beginning in cell A1 on every worksheet:

| Column | Header | Meaning |
|---|---|---|
| A | Section (Parent) | Second-level heading followed by its first-level parent in parentheses, or the first-level heading by itself when no child exists. |
| B | Subsection | Third-level heading. |
| C | Feature | Fourth-level heading. |
| D | Subfeature | Fifth-level heading. |
| E | Tested | Whether the feature was tested. |
| F | Destination Page | Actual relative URL path reached by navigation, if applicable and supplied. |
| G | Thoughts | My observations, questions, test outcomes, and suggestions relating to that row. |

### Map hierarchy to columns

If the heading hierarchy within a page is represented by a, a.b, a.b.c, a.b.c.d, and a.b.c.d.e, the corresponding row structure is:

`[a.b (a), a.b.c, a.b.c.d, a.b.c.d.e, Tested, Destination Page, Thoughts]`

Use the **heading titles only**, without section numbers. Repeat the complete applicable hierarchy on each row, so that every row remains understandable when the data is sorted or filtered.

- For a first-level heading with its own findings, enter that heading alone in column A.
- For a second-level heading, enter its title, followed by its first-level parent title in parentheses, in column A.
- For each deeper meaningful heading, populate the next hierarchy column. Leave unused hierarchy columns blank.
- Do not shift a shallower heading to the right merely because columns B–D are empty.
- If a hierarchy is deeper than the four available hierarchy columns, combine closely related structural levels into a clearly labeled cell rather than silently dropping a heading or inventing an extra column. If the correct relationships are unclear, ask for clarification.
- Create one row per independently evaluated feature, control, status, or section. A parent with its own findings receives its own row, even when its children receive separate rows.
- Do not create empty rows solely for organizational headings that have no direct findings or testing status. Their titles must still appear as context in applicable child rows.

### Examples of nested destination boundaries

- From /order, the Cart button has a View cart button that works (cart must have items) and sends to /order/cart. The Cart button and View cart button remain on /order. All nested evaluations of Continue shopping, Title and subtitle, Store pills, Store card, delivery/pickup, order items, scheduling, pickup location, suggestions and checkout are mapped to /order/cart, with their original hierarchy. Do not stop at the View cart navigation outcome. Continue shopping's destination is /order.
- On /order, Categories > Category buttons (/order?tag=categoryname) > All button navigates back to /order and may be redundant if categories can be deselected: retain on /order. Rest of the buttons points to the category results view: retain the navigation control on /order, but move the product ordering, popularity, category completeness and photographed-item observations into /order?tag=categoryname. Do not duplicate those thoughts on /order.
- See all (/order/vendors) with only a navigation finding remains on /order and does not justify a separate Stores worksheet. Likewise /order#products-near-you remains an anchor navigation within /order.
- Nested explicitly named features (e.g., +/− buttons and Trash button under order items) receive their own rows when independently tested; proposed controls (e.g., “maybe make a hide button”) remain thoughts.

### Example

Raw notes (bullet indentation represents the hierarchy):

- Supplier Orders Page (`/suppliers/orders`)
  - Body
    - Right body
      - Middle section (items)
        - Status: Confirmed
          - Maybe add the price column.
          - Mark out for delivery button
            - Works.

The worksheet `／suppliers／orders` must contain:

| Section (Parent) | Subsection | Feature | Subfeature | Tested | Destination Page | Thoughts |
|---|---|---|---|---|---|---|
| Right body (Body) | Middle section (items) | Status: Confirmed | | Yes | | Maybe add the price column. |
| Right body (Body) | Middle section (items) | Status: Confirmed | Mark out for delivery button | Yes | | Works. |

A navigation control evaluated on that same page could produce:

| Section (Parent) | Subsection | Feature | Subfeature | Tested | Destination Page | Thoughts |
|---|---|---|---|---|---|---|
| Add paper order button (Top section) | | | | Yes | /suppliers/orders/new | Works. |

Any substantive findings about the Add Paper Order page go on its own worksheet, not underneath this navigation row.

## 4. Testing status, destinations, and thoughts

### Tested

- Enter `Yes` by default for a feature explicitly evaluated or commented on in the testing notes, unless stated otherwise.
- Enter `No` for explicitly untested features (including those identified as untested according to the supplied formatting key).
- For a feature that was attempted but not adequately tested, preserve the distinction using `No — not adequately tested`, with the observed behavior in Thoughts. Do not mark a whole checkout process Yes if testing stopped early; distinguish successfully tested subfeatures from untested or partial parent functionality.
- Inspect underlining and explicit statements together. If a heading is underlined but a child thought reports a successful partial test, preserve both facts, use `No — not adequately tested` when full testing cannot be established, and flag the conflict for review. Do not silently override the source marker.
- `Yes` means the feature was tested or evaluated, not necessarily that it worked. A failed test may say Tested = Yes and Thoughts = “Doesn’t work.”
- Keep navigation testing distinct from testing destination functionality. Do not mark an entire destination page or all its controls as tested merely because the navigation worked.
- Do not assign a Tested value to General Notes entries or proposed features that do not yet exist.

### Destination Page

- Fill this column only for navigation with a destination explicitly supplied in the notes.
- Use the actual relative URL path with ordinary ASCII slashes, such as `/suppliers/orders/new`. The fullwidth slash replacement applies only to worksheet tab names.
- Preserve query strings and route capitalization when supplied. If a feature navigates back to the same page, record that path if the notes identify it. If the notes use /orders in one place and /order elsewhere, do not silently normalize them. Keep the exact source wording in both the destination and Thoughts where applicable, and flag the differing routes in General Notes. Never manufacture a discrepancy by changing one transcription.
- Leave the cell blank when navigation is not applicable or no destination is supplied. Do not put “N/A” or guess the path.
- A button that opens a file picker, modal, dropdown, or same-page action does not automatically have a destination page.

### Thoughts

- Put all direct thoughts belonging to the same evaluated feature in its Thoughts cell, each distinct thought on a new line.
- Preserve supporting thoughts beneath their parent using an indented new line. Do not turn supporting observations into separate evaluated feature rows.
- Preserve literal search queries and any result counts provided; explicitly no results means zero. Do not invent counts.
- Preserve both positive and negative findings, failures, uncertainties, questions, and recommendations. Preserve operational qualifiers and conditions exactly in meaning (e.g., “cart has to have items”, “delivery after 5”, and “stopped here”). Do not turn a specific requirement into a vague suggestion or remove a reported success from a partially tested parent.
- Preserve all meaningful nested supporting details and their indentation; when a lower-level bullet describes an actual independently evaluated feature, use the appropriate hierarchy cell rather than absorbing it into another feature’s thoughts.
- Keep Thoughts blank when none are supplied. Do not invent commentary for navigation rows or untested controls.

## 5. Excel formatting

Match the approved SARVA audit workbook.

- Use one native, filterable Excel table per worksheet; the headers are in row 1 and data starts in row 2. No extra title rows, numbering columns, or merged cells.
- Use the same seven headers and column order on every worksheet, including General Notes.
- Use a dark blue header row (approximately #245B9E) with bold white text, and alternating light-blue and white data rows. Use blue hierarchy titles in columns A–D and bold column A. Italicize the relevant button/control title cell, following the notes' color key or explicit control labels.
- Keep ordinary text clear and readable, use a consistent 10 pt font (Helvetica Neue to match the approved workbook, or a readable substitute if unavailable), and wrap long hierarchy titles, testing statuses, and thoughts. Adjust row heights to show all lines without clipping.
- Give the Thoughts column the most width, the Destination Page column enough width for typical relative URLs, and the Tested column a compact width. The approved workbook uses approximate widths of 230, 225, 175, 210, 76, 195, and 590 pixels for columns A–G, respectively; adjust only when needed to avoid clipping. Center the Tested values and left-align the rest.
- Freeze the first row and hide default gridlines. Preserve the filter controls in all tables. Do not merge data cells; repeated hierarchy values allow filtering and sorting.
- Retain the existing style and layout if I supply an approved workbook for updating.

## 6. Quality control and deliverable

Before returning the workbook:

1. Perform a **mandatory independent source-to-workbook reconciliation** after writing the workbook. Re-read the original notes in their original order, line/paragraph by line/paragraph (not merely the extracted rows or the output). Compare each item and each independent clause in the inventory to the actual saved worksheet, row and cell. Record each match, structural-only reference, or unresolved issue. Every substantive source finding must appear exactly once in its correct context; a cross-reference may point to its owning row but may not repeat the finding.
2. Perform a reverse reconciliation: every workbook finding must trace back to the source or to an explicitly retained existing workbook entry or clearly labeled ambiguity. Check for unsupported route changes, invented tests, missing qualifiers, and duplicates. Reconcile separately for each page, including nested pages. Count inventoried findings and count mapped findings; require zero unmatched substantive findings and zero duplicate substantive findings before declaring completion. If coverage is uncertain, disclose the unmatched items rather than claiming the file is complete.
3. Verify that worksheet boundaries match the page inventory, including evaluated dynamic views and nested destinations. Assert that every planned worksheet exists and contains its mapped findings, and that no unnecessary destination-only worksheet exists. Specifically check the deepest descendants of every navigation bullet.
4. Verify the four hierarchy columns contain titles only, that unused hierarchy levels are blank, and that the first column combines the second-level title with its first-level parent as specified.
5. Reconcile every destination against the supplied notes; verify actual ASCII URL paths in the Destination Page column and Excel-compatible versions in the tab names.
6. Check that the seven headers, style, filters, frozen header rows, and wrapped text are consistent across the workbook. Open/render and inspect the saved workbook to verify no content is clipped, displaced, or lost.
7. Return one downloadable .xlsx file, with all webpage worksheets in the same workbook. Do not produce separate page spreadsheets, Word documents, or a ZIP unless I specifically request them.
8. Briefly report any material assumptions, ambiguous notes, verification limitations, and a compact reconciliation summary (source items reviewed, page worksheets created or corrected, missing findings restored, and unresolved items). Do not claim to have independently tested webpage functionality.

## Input

I will attach or paste my raw hierarchical website-testing notes. Follow the instructions above and use any supplied existing workbook as the formatting reference.
