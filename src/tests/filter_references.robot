*** Settings ***
Resource  resource.robot
Suite Setup  Create Filtering References
Suite Teardown  Remove Filtering References
Test Setup  Homepage

*** Test Cases ***
Filter references by author
    Fill Text  id=filter_author  Author ${FILTER_TOKEN}
    Click  text="Suodata"
    Get Element Count  css=tbody tr  ==  5
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-article
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-conference
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-author

Filter references by title
    Fill Text  id=filter_title  ${FILTER_TOKEN} Shared title
    Click  text="Suodata"
    Get Element Count  css=tbody tr  ==  5
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-article
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-conference
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-title

Filter references by publication year
    Fill Text  id=filter_year  2024
    Click  text="Suodata"
    Fill Text  id=search  ${FILTER_TOKEN}
    Click  css=form[role="search"] button
    Get Element Count  css=tbody tr  ==  5
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-article
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-conference
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-year

Combine free-text search and all filters across reference types
    Fill Text  id=filter_author  Author ${FILTER_TOKEN}
    Fill Text  id=filter_title  ${FILTER_TOKEN} Shared title
    Fill Text  id=filter_year  2024
    Click  text="Suodata"
    Fill Text  id=search  ${FILTER_TOKEN}
    Click  css=form[role="search"] button
    Get Element Count  css=tbody tr  ==  3
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-book
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-article
    Filtering Reference Should Be Visible  ${FILTER_TOKEN}-conference
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-author
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-title
    Filtering Reference Should Not Be Visible  ${FILTER_TOKEN}-other-year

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
