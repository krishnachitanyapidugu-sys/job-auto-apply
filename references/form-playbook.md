# Form-filling playbook (learned the hard way)

## Finding jobs: use public feed APIs, not HTML

| ATS | Feed | Apply page |
|---|---|---|
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true` (and `/jobs/{id}?questions=true` to preview questions) | `https://job-boards.greenhouse.io/embed/job_app?for={board}&token={id}` (company sites often redirect the plain board URL; the embed URL always works) |
| Greenhouse EU | `https://boards-api.eu.greenhouse.io/v1/boards/{board}/jobs` | `https://job-boards.eu.greenhouse.io/{board}/jobs/{id}` |
| Rippling | `https://api.rippling.com/platform/api/ats/v1/board/{co}/jobs` | `https://ats.rippling.com/{co}/jobs/{uuid}/apply?jobBoardSlug={co}&jobId={uuid}&step=application` |
| SmartRecruiters | `https://api.smartrecruiters.com/v1/companies/{co}/postings` | posting page, then the "I'm interested" link |
| Workday | The `cxs` API often returns 429. Read the pages in a browser instead. | |

Read the full listing before shortlisting. Location, years and required languages often differ from what the title suggests.

## Universal tricks

### Native file picker intercept (LinkedIn Easy Apply, Keka, HARMAN and others)

Some "Upload resume" buttons create a hidden `<input type=file>` only when clicked, and the click opens an OS dialog the agent can't use. Intercept the click first:

```js
HTMLInputElement.prototype.click = (orig => function () {
  if (this.type === 'file') { if (!this.isConnected) document.body.appendChild(this); window.__fi = this; return; }
  return orig.call(this);
})(HTMLInputElement.prototype.click);
```

Then click the button, `find("hidden file-input")`, and call `file_upload` on that ref. Re-run the override after every navigation.

### Verify before submit

Dump every field and its value with JS, and fix anything EMPTY or wrong:

```js
[...document.querySelectorAll('form input,form select,form textarea')]
  .filter(e=>e.type!=='hidden'&&e.type!=='file')
  .map(e=>(document.querySelector(`label[for="${e.id}"]`)?.innerText||e.name||e.id).slice(0,40)+' = '+
    (e.type==='checkbox'?e.checked:e.tagName==='SELECT'?e.options[e.selectedIndex]?.text:e.value))
```

Don't return raw URLs with query strings from JS: some tools block that output. Return `hostname + pathname` instead.

### Setting values in React forms

Use `form_input` where it works. When filling many fields by JS, use the native setter so React notices the change:

```js
const set=(el,v)=>{Object.getOwnPropertyDescriptor(el.constructor.prototype,'value').set.call(el,v);
  ['input','change','blur'].forEach(t=>el.dispatchEvent(new Event(t,{bubbles:true})));};
```

For radio buttons, call `.click()` on the input or its label.

## LinkedIn

- **Easy Apply:** contact page (prefilled) → resume page (use the file-picker intercept, then upload the tailored PDF; it becomes the selected one) → screening questions → Review → Submit. The dialog scrolls; scroll it to reach Next / Review.
- Number-only fields (CTC, years) reject text like "9 LPA". Enter digits only, e.g. `900000`.
- **"Apply on company website":** the link is `linkedin.com/safety/go/?url=<real url>`. Decode `url` and navigate there directly.
- Untick "Follow <company>" if the user prefers. Dismiss "Open to work" and "Update profile" prompts with **Not now**.

## Greenhouse

1. Click **Apply** to reveal the form, then list the fields (verify snippet above).
2. Fill text fields with **`form_input`**, not coordinate clicks plus typing: the page scrolls and text lands in the wrong field.
3. Resume: `file_upload` to the first `file-input "Attach"` ref.
4. **React-select dropdowns:** click the combobox, type a filter, then press **Tab** (Enter can submit the form). When the first match is wrong, click the option by ref instead. "India" matches *British Indian Ocean Territory* first, "No" can match "Yes, I will require sponsorship...", and "Master" matches MBA first.
5. Location autocomplete: type the city, wait 3 s, click the full option. Clear existing text with End plus BackSpace×N.
6. Re-verify after each dropdown, because fields sometimes get cleared silently.
7. Some boards send an **email verification code** after Submit. Stop and ask the user to type it. reCAPTCHA is also the user's to do.

## Rippling

- Upload the resume first. The parser **swaps first and last name** and appends to fields that already hold text, so reset those fields with `form_input`.
- Choose No for SMS consent. After Apply the page grays out for about 10 s; wait rather than clicking again.

## Keka (`*.keka.com/careers`)

- Upload the resume (file-picker intercept or the hidden file input). The parser fills the fields, often with the **name order wrong**, so fix first and last name.
- Set the country code (`+91`, etc.) and notice period ("Available to join in days").
- The **text captcha** at the bottom is the user's job. Tick the consent box only if the profile says the user approved it.

## Simple hosted forms (e.g. jobs.clanx.ai, many startup pages)

- Usually no account is needed. Fill the fields with the native-setter JS and upload the resume to the visible file input.
- Long essay questions: write them from `resume_bank.json` facts and a quick read of the company website. Never invent metrics.

## Account-based portals (Workday, amazon.jobs, HARMAN, D. E. Shaw and others)

- A login, account creation or password is the user's job. Fill what you can, then stop and hand over.
- **amazon.jobs:** once the user is logged in, go to `account.amazon.jobs/en-US/applicant/jobs/<id>/apply`. The sections are mostly prefilled from the account. Answer the job-specific selects and Work Eligibility radios. On the Review page, **replace the resume** with the tailored PDF via the hidden "Replace Resume" file input, then Submit. The success URL ends in `summary?result=success`.
- **HARMAN-style (select2) dropdowns** load their options over the network:
  ```js
  const $e=jQuery(el); $e.select2('open'); const f=document.querySelector('.select2-container--open .select2-search__field');
  f.value='India'; f.dispatchEvent(new Event('input',{bubbles:true})); f.dispatchEvent(new KeyboardEvent('keyup',{bubbles:true}));
  // wait about 2 s, then dispatch mouseup on the matching .select2-results__option
  ```

## SmartRecruiters

- The fields are **shadow-DOM** web components, so `find` and `read_page` can't see them. Fill them with coordinate clicks plus typing, taking a screenshot after each group.
- Autocompletes: type, wait 2 s, click the suggestion. **Escape clears the field.**
- **Resume upload can't be automated.** Leave the tab open for the user. Don't serve the file from a local HTTP server: Chrome shows a local-network permission prompt.

## Tab hygiene

- Keep one tab per form that is waiting on the user. Do other work in a **new** tab.
- Close the tabs you finished with.
