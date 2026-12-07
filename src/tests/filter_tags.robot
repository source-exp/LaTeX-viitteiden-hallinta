*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Homepage

*** Test Cases ***
Search and filter references by tags
    Add Reference  book  filter-tag-book  Filter Author  Book with research tag
    ...  2024  publisher=Publisher  tags=quantum-research
    Add Reference  article  filter-tag-article  Filter Author  Article with research tag
    ...  2023  journal=Journal  tags=quantum-research
    Add Reference  conference_article  filter-tag-conference  Other Author
    ...  Conference with research tag  2024  booktitle=Proceedings
    ...  tags=quantum-research
    Add Reference  book  filter-tag-other  Filter Author  Book with another tag
    ...  2024  publisher=Publisher  tags=seminar

    Click  id=filter-toggle
    Fill Text  id=filter_tag  research
    Click  text="Suodata tulokset"
    Get Element Count  css=tbody tr  ==  3
    Get Text  css=tbody  contains  filter-tag-book
    Get Text  css=tbody  contains  filter-tag-article
    Get Text  css=tbody  contains  filter-tag-conference
    Get Text  css=tbody  not contains  filter-tag-other

    Fill Text  id=filter_author  Filter Author
    Fill Text  id=filter_year  2024
    Click  text="Suodata tulokset"
    Get Element Count  css=tbody tr  ==  1
    Get Text  css=tbody  contains  filter-tag-book
    Get Property  id=filter_tag  value  ==  research

    Go To  http://localhost:5001
    Fill Text  id=search  quantum-research
    Click  css=form[role="search"] button
    Get Element Count  css=tbody tr  ==  3
    ${tag_link}=  Set Variable
    ...  css=tbody tr:has(td:text-is("filter-tag-book")) .tags a
    Click  ${tag_link}
    Get Property  id=filter_tag  value  ==  quantum-research
    Get Element Count  css=tbody tr  ==  3

    Go To  http://localhost:5001
    Remove Reference  filter-tag-book
    Remove Reference  filter-tag-article
    Remove Reference  filter-tag-conference
    Remove Reference  filter-tag-other

*** Keywords ***
Remove Reference
    [Arguments]  ${cite_key}
    ${row}=  Set Variable  css=tbody tr:has(td:text-is("${cite_key}"))
    Handle Future Dialogs  action=accept
    Click  ${row} >> text="Poista"
