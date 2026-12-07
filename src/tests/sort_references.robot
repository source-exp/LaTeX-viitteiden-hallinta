*** Settings ***
Resource  resource.robot
Suite Setup  Create Sorting References
Suite Teardown  Remove Sorting References
Test Setup  Homepage

*** Test Cases ***
Sort references by publication year
    Sorting Results Should Be  year  asc
    ...  Zulu  Zulu  Zulu  Mike  Mike  Mike  Alpha  Alpha  Alpha
    Sorting Results Should Be  year  desc
    ...  Alpha  Alpha  Alpha  Mike  Mike  Mike  Zulu  Zulu  Zulu

Sort references by name
    Sorting Results Should Be  title  asc
    ...  Alpha  Alpha  Alpha  Mike  Mike  Mike  Zulu  Zulu  Zulu
    Sorting Results Should Be  title  desc
    ...  Zulu  Zulu  Zulu  Mike  Mike  Mike  Alpha  Alpha  Alpha

Sort references by insertion order
    Go To  http://localhost:5001/?q=${SORT_TOKEN}&sort_by=id&sort_order=asc
    Reference Type Results Should Be  Kirja  Zulu  Alpha  Mike
    Reference Type Results Should Be  Artikkeli  Zulu  Alpha  Mike
    Reference Type Results Should Be  Konferenssiartikkeli  Zulu  Alpha  Mike
    Go To  http://localhost:5001/?q=${SORT_TOKEN}&sort_by=id&sort_order=desc
    Reference Type Results Should Be  Kirja  Mike  Alpha  Zulu
    Reference Type Results Should Be  Artikkeli  Mike  Alpha  Zulu
    Reference Type Results Should Be  Konferenssiartikkeli  Mike  Alpha  Zulu

*** Keywords ***
Create Sorting References
    Open And Configure Browser
    ${timestamp}=  Evaluate  time.time_ns()  modules=time
    Set Suite Variable  ${SORT_TOKEN}  sort-${timestamp}
    Homepage

    Add Reference  book  ${SORT_TOKEN}-book-zulu  Robot ${SORT_TOKEN}
    ...  ${SORT_TOKEN} Zulu  2001  publisher=Test publisher
    Add Reference  book  ${SORT_TOKEN}-book-alpha  Robot ${SORT_TOKEN}
    ...  ${SORT_TOKEN} Alpha  2003  publisher=Test publisher
    Add Reference  book  ${SORT_TOKEN}-book-mike  Robot ${SORT_TOKEN}
    ...  ${SORT_TOKEN} Mike  2002  publisher=Test publisher

    Add Reference  article  ${SORT_TOKEN}-article-zulu  Robot ${SORT_TOKEN}
    ...  ${SORT_TOKEN} Zulu  2001  journal=Test journal
    Add Reference  article  ${SORT_TOKEN}-article-alpha  Robot ${SORT_TOKEN}
    ...  ${SORT_TOKEN} Alpha  2003  journal=Test journal
    Add Reference  article  ${SORT_TOKEN}-article-mike  Robot ${SORT_TOKEN}
    ...  ${SORT_TOKEN} Mike  2002  journal=Test journal

    Add Reference  conference_article  ${SORT_TOKEN}-conference-zulu
    ...  Robot ${SORT_TOKEN}  ${SORT_TOKEN} Zulu  2001
    ...  booktitle=Test conference
    Add Reference  conference_article  ${SORT_TOKEN}-conference-alpha
    ...  Robot ${SORT_TOKEN}  ${SORT_TOKEN} Alpha  2003
    ...  booktitle=Test conference
    Add Reference  conference_article  ${SORT_TOKEN}-conference-mike
    ...  Robot ${SORT_TOKEN}  ${SORT_TOKEN} Mike  2002
    ...  booktitle=Test conference

Remove Sorting References
    Homepage
    FOR  ${reference_type}  IN  book  article  conference
        FOR  ${label}  IN  zulu  alpha  mike
            Remove Sorting Reference  ${SORT_TOKEN}-${reference_type}-${label}
        END
    END
    Close Browser

Remove Sorting Reference
    [Arguments]  ${cite_key}
    ${row}=  Set Variable  css=tbody tr:has(td:text-is("${cite_key}"))
    ${count}=  Get Element Count  ${row}
    IF  ${count} > 0
        Handle Future Dialogs  action=accept
        Click  ${row} >> text="Poista"
    END

Sorting Results Should Be
    [Arguments]  ${sort_by}  ${sort_order}  @{titles}
    Go To  http://localhost:5001/?q=${SORT_TOKEN}&sort_by=${sort_by}&sort_order=${sort_order}
    Get Element Count  css=tbody tr  ==  5
    Reference Title Should Be  1  ${titles}[0]
    Reference Title Should Be  2  ${titles}[1]
    Reference Title Should Be  3  ${titles}[2]
    Reference Title Should Be  4  ${titles}[3]
    Reference Title Should Be  5  ${titles}[4]
    Go To  http://localhost:5001/?q=${SORT_TOKEN}&sort_by=${sort_by}&sort_order=${sort_order}&page=2
    Get Element Count  css=tbody tr  ==  4
    Reference Title Should Be  1  ${titles}[5]
    Reference Title Should Be  2  ${titles}[6]
    Reference Title Should Be  3  ${titles}[7]
    Reference Title Should Be  4  ${titles}[8]

Reference Title Should Be
    [Arguments]  ${row}  ${title}
    Get Text  css=tbody tr:nth-child(${row}) > td:nth-child(4)  ==  ${SORT_TOKEN} ${title}

Reference Type Results Should Be
    [Arguments]  ${type_label}  ${first}  ${second}  ${third}
    ${titles}=  Evaluate JavaScript  ${None}
    ...  (type) => Array.from(document.querySelectorAll("tbody tr"))
    ...      .filter((row) => row.cells[0].textContent.trim() === type)
    ...      .map((row) => row.cells[3].textContent.trim())
    ...  arg=${type_label}
    Should Be Equal  ${titles}[0]  ${SORT_TOKEN} ${first}
    Should Be Equal  ${titles}[1]  ${SORT_TOKEN} ${second}
    Should Be Equal  ${titles}[2]  ${SORT_TOKEN} ${third}
