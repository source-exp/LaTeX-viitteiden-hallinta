*** Settings ***
Resource  resource.robot
Suite Setup  Create Filtering References
Suite Teardown  Remove Filtering References
Test Setup  Homepage

*** Test Cases ***
Filter options can be expanded and collapsed
    Get Element Count  css=details.filter-card[open]  ==  0
    Click  id=filter-toggle
    Get Element Count  css=details.filter-card[open]  ==  1
    Click  id=filter-toggle
    Get Element Count  css=details.filter-card[open]  ==  0

Clear filters and restore all reference types
    Click  id=filter-toggle
    Fill Text  id=filter_author  Author ${FILTER_TOKEN}
    Click  id=filter_type_book
    Click  text="Suodata tulokset"
    Get Element Count  css=tbody tr  ==  1
    Click  text="Tyhjennä suodatus"
    Get Property  id=filter_author  value  ==  ${EMPTY}
    Get Element Count  css=#filter_type_book:checked  ==  0
    Get Element Count  css=tbody tr:has(td:text-is("${FILTER_TOKEN}-article"))  ==  1

Clear every filter while keeping the search and sort
    Go To
    ...  http://localhost:5001/?q=${FILTER_TOKEN}&author=Author%20${FILTER_TOKEN}&title=${FILTER_TOKEN}%20Shared%20title&year=2024&tag=missing&types=book&sort_by=title&sort_order=asc
    Click  text="Tyhjennä suodatus"
    Get Property  id=filter_author  value  ==  ${EMPTY}
    Get Property  id=filter_title  value  ==  ${EMPTY}
    Get Property  id=filter_year  value  ==  ${EMPTY}
    Get Property  id=filter_tag  value  ==  ${EMPTY}
    Get Element Count  css=.listing-filter-types input:checked  ==  0
    Get Element Count  css=tbody tr  ==  5
    ${url}=  Get Url
    Should Contain  ${url}  q=${FILTER_TOKEN}
    Should Contain  ${url}  sort_by=title
    Should Contain  ${url}  sort_order=asc
    Should Not Contain  ${url}  author=
    Click  text="Seuraava"
    Get Element Count  css=tbody tr  ==  1
    ${url}=  Get Url
    Should Contain  ${url}  q=${FILTER_TOKEN}
    Should Contain  ${url}  sort_by=title
    Should Contain  ${url}  sort_order=asc
    Should Contain  ${url}  page=2

Filter references by author
    Click  id=filter-toggle
    Fill Text  id=filter_author  Author ${FILTER_TOKEN}
    Click  text="Suodata tulokset"
    Get Element Count  css=tbody tr  ==  5
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-article
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-conference
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-author

Filter references by citation key across all types
    Click  id=filter-toggle
    Fill Text  id=filter_cite_key  ${FILTER_TOKEN}-article
    Click  text="Suodata tulokset"
    Get Element Count  css=tbody tr  ==  1
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-article
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-conference

Filter references by title
    Click  id=filter-toggle
    Fill Text  id=filter_title  ${FILTER_TOKEN} Shared title
    Click  text="Suodata tulokset"
    Get Element Count  css=tbody tr  ==  5
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-article
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-conference
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-title

Filter references by publication year
    Click  id=filter-toggle
    Fill Text  id=filter_year  2024
    Click  text="Suodata tulokset"
    Fill Text  id=search  ${FILTER_TOKEN}
    Click  css=form[role="search"] button
    Get Element Count  css=tbody tr  ==  5
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-article
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-conference
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-year

Combine free-text search and all filters across reference types
    Click  id=filter-toggle
    Fill Text  id=filter_author  Author ${FILTER_TOKEN}
    Fill Text  id=filter_title  ${FILTER_TOKEN} Shared title
    Fill Text  id=filter_year  2024
    Click  text="Suodata tulokset"
    Fill Text  id=search  ${FILTER_TOKEN}
    Click  css=form[role="search"] button
    Get Element Count  css=tbody tr  ==  3
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-article
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-conference
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-author
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-title
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-year

Filter by multiple reference types and preserve them in search
    Click  id=filter-toggle
    Fill Text  id=filter_author  Author ${FILTER_TOKEN}
    Fill Text  id=filter_year  2024
    Click  id=filter_type_book
    Click  id=filter_type_conference
    Click  text="Suodata tulokset"
    Get Element Count  css=tbody tr  ==  2
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-conference
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-article

    Fill Text  id=search  ${FILTER_TOKEN}
    Click  css=form[role="search"] button
    Get Element Count  css=tbody tr  ==  2
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-conference
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-article
    ${book_row}=  Set Variable  css=tbody tr:has(td:text-is("${FILTER_TOKEN}-book"))
    Click  ${book_row} >> text="Muokkaa"
    Get Element Count  css=form.reference-form input[name="listing_types"]  ==  2
    Get Element Count  css=form.reference-form input[name="listing_types"][value="book"]  ==  1
    Get Element Count
    ...  css=form.reference-form input[name="listing_types"][value="conference_article"]  ==  1

Search suggestions include reference values
    Get Element Count
    ...  css=datalist#reference-suggestions option[value="${FILTER_TOKEN}-book"]  ==  1

*** Keywords ***
Create Filtering References
    Open And Configure Browser
    ${timestamp}=  Evaluate  time.time_ns()  modules=time
    Set Suite Variable  ${FILTER_TOKEN}  filter-${timestamp}
    Homepage

    Add Reference  book  ${FILTER_TOKEN}-book  Author ${FILTER_TOKEN}
    ...  ${FILTER_TOKEN} Shared title  2024  publisher=Test publisher
    Add Reference  article  ${FILTER_TOKEN}-article  Author ${FILTER_TOKEN}
    ...  ${FILTER_TOKEN} Shared title  2024  journal=Test journal
    Add Reference  conference_article  ${FILTER_TOKEN}-conference
    ...  Author ${FILTER_TOKEN}  ${FILTER_TOKEN} Shared title  2024
    ...  booktitle=Test conference

    Add Reference  book  ${FILTER_TOKEN}-other-author  Other ${FILTER_TOKEN}
    ...  ${FILTER_TOKEN} Shared title  2024  publisher=Test publisher
    Add Reference  article  ${FILTER_TOKEN}-other-title  Author ${FILTER_TOKEN}
    ...  ${FILTER_TOKEN} Other title  2024  journal=Test journal
    Add Reference  conference_article  ${FILTER_TOKEN}-other-year
    ...  Author ${FILTER_TOKEN}  ${FILTER_TOKEN} Shared title  2023
    ...  booktitle=Test conference

Remove Filtering References
    Homepage
    FOR  ${cite_key}  IN
    ...  ${FILTER_TOKEN}-book
    ...  ${FILTER_TOKEN}-article
    ...  ${FILTER_TOKEN}-conference
    ...  ${FILTER_TOKEN}-other-author
    ...  ${FILTER_TOKEN}-other-title
    ...  ${FILTER_TOKEN}-other-year
        Remove Filtering Reference  ${cite_key}
    END
    Close Browser

Remove Filtering Reference
    [Arguments]  ${cite_key}
    ${row}=  Set Variable  css=tbody tr:has(td:text-is("${cite_key}"))
    ${count}=  Get Element Count  ${row}
    IF  ${count} > 0
        Handle Future Dialogs  action=accept
        Click  ${row} >> text="Poista"
    END

Filtering Reference Should Be Visible
    [Arguments]  ${cite_key}
    Get Element Count  css=tbody tr:has(td:text-is("${cite_key}"))  ==  1

Filtering Reference Should Not Be Visible
    [Arguments]  ${cite_key}
    Get Element Count  css=tbody tr:has(td:text-is("${cite_key}"))  ==  0
