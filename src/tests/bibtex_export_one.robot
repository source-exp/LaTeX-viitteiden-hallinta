*** Settings ***
Resource  resource.robot
Suite Setup  Create BibTeX Export Test References
Suite Teardown  Remove BibTeX Export Test References
Test Setup  Homepage

*** Test Cases ***
Export Single Book
    Export Reference  bibtex-export-book  @book{bibtex-export-book,
    ...  publisher = "Test Publisher"
    ...  bibtex-export-article  bibtex-export-conference

Export Single Article
    Export Reference  bibtex-export-article  @article{bibtex-export-article,
    ...  Test Journal
    ...  bibtex-export-book  bibtex-export-conference

Export Single Conference Article
    Export Reference  bibtex-export-conference  @inproceedings{bibtex-export-conference,
    ...  booktitle = "Test Conference"
    ...  bibtex-export-book  bibtex-export-article

*** Keywords ***
Create BibTeX Export Test References
    Open And Configure Browser
    Homepage
    Add Reference  book  bibtex-export-book  Test Author  Book title  2024
    ...  publisher=Test Publisher
    Add Reference  article  bibtex-export-article  Article Author  Article title  2023
    ...  journal=Test Journal  volume=5  number=2  pages=10-20
    Add Reference  conference_article  bibtex-export-conference
    ...  Conference Author  Conference title  2022
    ...  booktitle=Test Conference

Remove BibTeX Export Test References
    Remove BibTeX Test References
    Close Browser

Export Reference
    [Arguments]  ${cite_key}  ${entry}  ${expected_field}  ${other_key_one}  ${other_key_two}
    ${path}=  Set Variable  ${OUTPUT_DIR}/${cite_key}.bib
    ${row}=  Set Variable  css=tbody tr:has(td:text-is("${cite_key}"))
    ${download}=  Promise To Wait For Download  saveAs=${path}
    Click  ${row} >> text="BibTeX"
    Wait For  ${download}
    File Should Exist  ${path}
    ${content}=  Get File  ${path}
    Should Contain  ${content}  ${entry}
    Should Contain  ${content}  ${expected_field}
    Should Not Contain  ${content}  ${other_key_one}
    Should Not Contain  ${content}  ${other_key_two}
