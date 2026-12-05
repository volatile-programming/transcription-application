# Visual test guide

How to check that the UI looks and behaves right. Functional checks are in [testing-guides.md](testing-guides.md).

## Setup

- Have at least three transcripts: one done, one processing, one with an error.
- Have one transcript with two or more translations.
- Test in the browsers listed in [REQUIREMENTS.md](../REQUIREMENTS.md).

## Checks

| ID | Where | Check |
| --- | --- | --- |
| V1 | All pages, light theme | Readable text, consistent spacing, cards aligned, no horizontal scrollbar. |
| V2 | All pages, dark theme (switch the OS or browser to dark) | Background, cards, inputs and badges all switch to dark. No white boxes or unreadable text. |
| V3 | Width 375 px (browser dev tools, mobile view) | Upload form fields stack in one column. Buttons wrap and stay usable. The table can be read. |
| V4 | Upload area | Hover and dragging a file over it highlight the border. After choosing a file, its name replaces the prompt. |
| V5 | During upload | Progress bar and "Uploading… N%" are shown, and the button is disabled. |
| V6 | Transcript list | Status badges have distinct colours: done green, queued/processing amber, error red. Rows highlight on hover and the whole row is clickable. |
| V7 | Transcript page while processing | Spinner and percentage update about every 2 seconds without a full page reload, until the page reloads with the text. |
| V8 | Transcript page when done | Long text scrolls inside the card instead of stretching the page. Line breaks are kept. |
| V9 | Edit mode | Clicking **Edit** hides the text and shows the form. **Cancel** restores the text. |
| V10 | Translate | While translating, the spinner and message are shown and the button is disabled. Disabled providers are greyed out with the reason. |
| V11 | Copy buttons | Label changes to "Copied" for about a second. |
| V12 | Error states | A failed transcription shows the error in red. A failed translation shows a red notice above the translations. |
| V13 | Page load | With the browser cache cleared, the home page loads with no requests to external hosts (dev tools, Network tab). |
