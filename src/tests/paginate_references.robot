*** Settings ***
Resource  resource.robot
Suite Setup  Create Pagination References
Suite Teardown  Remove Pagination References
Test Setup  Homepage

*** Test Cases ***
Fit The Reference List On A Desktop Viewport
    Set Viewport Size  1440  900
    Go To  http://localhost:5001/?q=${PAGINATION_TOKEN}
    ${scroll_height}=  Evaluate JavaScript  ${None}
    ...  () => document.documentElement.scrollHeight
    ${viewport_height}=  Evaluate JavaScript  ${None}
    ...  () => window.innerHeight
    ${fits}=  Evaluate JavaScript  ${None}
    ...  () => document.documentElement.scrollHeight <= window.innerHeight
    Should Be True
    ...  ${fits}
    ...  Reference list exceeds the viewport (${scroll_height}px > ${viewport_height}px)

Hide Pagination Controls When Results Fit On One Page
    Go To  http://localhost:5001/?q=${PAGINATION_TOKEN}&types=book
    Get Element Count  css=tbody tr  ==  9
    Get Element Count  css=nav.pagination  ==  0

Show No More Than Ten References On A Page
    Go To  http://localhost:5001/?q=${PAGINATION_TOKEN}
    Get Element Count  css=tbody tr  ==  10
    Get Element Count  css=tbody tr:has(td:text-is("Kirja"))  ==  9
    Get Element Count  css=tbody tr:has(td:text-is("Artikkeli"))  ==  1
    Get Element Count  css=.pagination a:text-is("Edellinen")  ==  0
    Click  text="Seuraava"
    Get Element Count  css=tbody tr  ==  2
    Get Element Count  css=tbody tr:has(td:text-is("Artikkeli"))  ==  2
    Get Element Count  css=.pagination a:text-is("Edellinen")  ==  1
    ${url}=  Get Url
    Should Contain  ${url}  q=${PAGINATION_TOKEN}
    Should Contain  ${url}  page=2
    Click  text="Edellinen"
    Get Element Count  css=tbody tr  ==  10

Jump Directly To A Selected Page
    Go To  http://localhost:5001/?q=${PAGINATION_TOKEN}
    Click  css=.pagination a:text-is("2")
    Get Element Count  css=tbody tr  ==  2
    Get Text  css=.pagination [aria-current="page"]  ==  2
    Click  css=.pagination a:text-is("1")
    Get Element Count  css=tbody tr  ==  10

Clamp A Page Number Beyond The Last Page
    Go To  http://localhost:5001/?q=${PAGINATION_TOKEN}&page=999
    Get Element Count  css=tbody tr  ==  2
    Get Text  css=.pagination [aria-current="page"]  ==  2

*** Keywords ***
Create Pagination References
    Open And Configure Browser
    ${timestamp}=  Evaluate  time.time_ns()  modules=time
    Set Suite Variable  ${PAGINATION_TOKEN}  pagination-${timestamp}
    Homepage
    FOR  ${index}  IN RANGE  1  10
        Add Reference  book  ${PAGINATION_TOKEN}-book-${index}
        ...  Pagination author  ${PAGINATION_TOKEN} book ${index}
        ...  2020  publisher=Test publisher
    END
    FOR  ${index}  IN RANGE  1  4
        Add Reference  article  ${PAGINATION_TOKEN}-article-${index}
        ...  Pagination author  ${PAGINATION_TOKEN} article ${index}
        ...  2020  journal=Test journal
    END

Remove Pagination References
    FOR  ${index}  IN RANGE  1  10
        Remove Pagination Reference
        ...  ${PAGINATION_TOKEN}-book-${index}
    END
    FOR  ${index}  IN RANGE  1  4
        Remove Pagination Reference
        ...  ${PAGINATION_TOKEN}-article-${index}
    END
    Close Browser

Remove Pagination Reference
    [Arguments]  ${cite_key}
    Homepage
    Fill Text  id=search  ${PAGINATION_TOKEN}
    Click  css=form[role="search"] button
    ${row}=  Set Variable  css=tbody tr:has(td:text-is("${cite_key}"))
    ${count}=  Get Element Count  ${row}
    IF  ${count} > 0
        Handle Future Dialogs  action=accept
        Click  ${row} >> text="Poista"
    END
