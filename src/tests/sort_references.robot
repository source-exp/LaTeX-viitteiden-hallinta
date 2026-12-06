*** Settings ***
Resource  resource.robot
Suite Setup  Create Sorting References
Suite Teardown  Remove Sorting References
Test Setup  Homepage

*** Test Cases ***
Sort references by publication year
    Sorting Results Should Be  year  asc  Zulu  Mike  Alpha
    Sorting Results Should Be  year  desc  Alpha  Mike  Zulu

Sort references by name
    Sorting Results Should Be  title  asc  Alpha  Mike  Zulu
    Sorting Results Should Be  title  desc  Zulu  Mike  Alpha

Sort references by insertion order
    Sorting Results Should Be  id  asc  Zulu  Alpha  Mike
    Sorting Results Should Be  id  desc  Mike  Alpha  Zulu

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
    [Arguments]  ${sort_by}  ${sort_order}  ${first}  ${second}  ${third}
    Go To  http://localhost:5001/?q=${SORT_TOKEN}&sort_by=${sort_by}&sort_order=${sort_order}
    Get Element Count  css=tbody tr  ==  5
    Reference Title Should Be  1  ${first}
    Reference Title Should Be  2  ${second}
    Reference Title Should Be  3  ${third}
    Reference Title Should Be  4  ${first}
    Reference Title Should Be  5  ${second}
    Go To  http://localhost:5001/?q=${SORT_TOKEN}&sort_by=${sort_by}&sort_order=${sort_order}&page=2
    Get Element Count  css=tbody tr  ==  4
    Reference Title Should Be  1  ${third}
    Reference Title Should Be  2  ${first}
    Reference Title Should Be  3  ${second}
    Reference Title Should Be  4  ${third}

Reference Title Should Be
    [Arguments]  ${row}  ${title}
    Get Text  css=tbody tr:nth-child(${row}) > td:nth-child(4)  ==  ${SORT_TOKEN} ${title}
