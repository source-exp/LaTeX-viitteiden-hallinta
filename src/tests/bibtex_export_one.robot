*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Homepage
Test Teardown  Remove BibTeX Test References

*** Test Cases ***
Export Single Reference
    Add Reference  book  bibtex-export-book  Test Author  Book title  2024  publisher=Test Publisher
    ${path}=  Set Variable  ${OUTPUT_DIR}/export.bib
    ${download}=  Promise To Wait For Download  saveAs=${path}
    Click  text="BibTeX"
    Wait For  ${download}
    File Should Exist  ${path}
    ${content}=  Get File  ${path}
    Should Contain  ${content}  @book{bibtex-export-book
