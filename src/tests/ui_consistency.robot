*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser

*** Test Cases ***
Main And Form Views Use The Shared Design System
    Homepage
    Shared Stylesheet And Theme Should Be Present

    Click  text="Lisää viite"
    Shared Stylesheet And Theme Should Be Present

Keyboard Navigation Shows A Visible Focus Indicator
    Homepage
    Press Keys  css=body  Tab
    ${focused_element}=  Evaluate JavaScript  ${None}
    ...  () => document.activeElement.tagName
    ${outline_style}=  Evaluate JavaScript  ${None}
    ...  () => getComputedStyle(document.activeElement).outlineStyle
    Should Be Equal As Strings  ${focused_element}  A
    Should Not Be Equal As Strings  ${outline_style}  none

Interactive Controls Do Not Overlap At Common Viewport Widths
    FOR  ${width}  IN  390  520  760  1280
        Homepage
        Set Viewport Size  ${width}  844
        Visible Controls Fit Without Overlap

        Click  id=filter-toggle
        Visible Controls Fit Without Overlap

        Click  text="Lisää viite"
        Visible Controls Fit Without Overlap
    END

*** Keywords ***
Shared Stylesheet And Theme Should Be Present
    ${stylesheet}=  Evaluate JavaScript  ${None}
    ...  () => document.querySelector('link[rel="stylesheet"]').getAttribute("href")
    ${theme_color}=  Evaluate JavaScript  ${None}
    ...  () => getComputedStyle(document.documentElement)
    ...      .getPropertyValue("--accent").trim()
    Should End With  ${stylesheet}  /static/app.css
    Should Not Be Empty  ${theme_color}

Visible Controls Fit Without Overlap
    ${layout_json}=  Evaluate JavaScript  ${None}
    ...  () => {
    ...      const controls = Array.from(
    ...          document.querySelectorAll(
    ...              "main a, main button, main input, main select, main textarea",
    ...          ),
    ...      ).filter((element) => {
    ...          const rect = element.getBoundingClientRect();
    ...          return rect.width > 0 && rect.height > 0;
    ...      });
    ...          const bounds = (selector) => {
    ...              const element = document.querySelector(selector);
    ...              const rect = element?.getBoundingClientRect();
    ...              return rect
    ...                  ? [rect.left, rect.top, rect.width, rect.height]
    ...                  : null;
    ...          };
    ...          const overlaps = [];
    ...      for (let first = 0; first < controls.length; first += 1) {
    ...          for (let second = first + 1; second < controls.length; second += 1) {
    ...              const a = controls[first];
    ...              const b = controls[second];
    ...              if (a.contains(b) || b.contains(a)) continue;
    ...              const left = a.getBoundingClientRect();
    ...              const right = b.getBoundingClientRect();
    ...              if (
    ...                  Math.min(left.right, right.right) - Math.max(left.left, right.left) > 1
    ...                  && Math.min(left.bottom, right.bottom) - Math.max(left.top, right.top) > 1
    ...              ) overlaps.push({
    ...                  viewport: window.innerWidth,
    ...                  first: {
    ...                      tag: a.tagName,
    ...                      id: a.id,
    ...                      className: a.className,
    ...                      rect: [left.left, left.top, left.width, left.height],
    ...                  },
    ...                  second: {
    ...                      tag: b.tagName,
    ...                      id: b.id,
    ...                      className: b.className,
    ...                      rect: [right.left, right.top, right.width, right.height],
    ...                  },
    ...                  containers: {
    ...                      listingTools: bounds(".listing-tools"),
    ...                      filterCard: bounds(".filter-card"),
    ...                      filterForm: bounds(".filter-form"),
    ...                      resultsToolbar: bounds(".results-toolbar"),
    ...                      sortForm: bounds(".sort-form"),
    ...                  },
    ...                      filterState: (() => {
    ...                          const card = document.querySelector(".filter-card");
    ...                          const content = document.querySelector(
    ...                              ".filter-dropdown-content",
    ...                          );
    ...                          return {
    ...                              open: card.open,
    ...                              cardDisplay: getComputedStyle(card).display,
    ...                              cardPosition: getComputedStyle(card).position,
    ...                              cardHeight: card.clientHeight,
    ...                              cardScrollHeight: card.scrollHeight,
    ...                              contentDisplay: getComputedStyle(content).display,
    ...                              contentPosition: getComputedStyle(content).position,
    ...                              contentHeight: content.clientHeight,
    ...                          };
    ...                      })(),
    ...                  });
    ...          }
    ...      }
    ...      return JSON.stringify({
    ...          horizontalOverflow:
    ...              document.documentElement.scrollWidth > window.innerWidth,
    ...          offscreenControls: controls.filter((element) => {
    ...              const rect = element.getBoundingClientRect();
    ...              return rect.left < 0 || rect.right > window.innerWidth;
    ...          }).length,
    ...          overlaps,
    ...      });
    ...  }
    ${layout}=  Evaluate  json.loads($layout_json)  modules=json
    Should Not Be True  ${layout}[horizontalOverflow]
    Should Be Equal As Numbers  ${layout}[offscreenControls]  0
    Should Be Empty  ${layout}[overlaps]
