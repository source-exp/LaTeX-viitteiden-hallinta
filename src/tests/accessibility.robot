*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Homepage
Test Teardown  Remove Accessibility Test Reference

*** Test Cases ***
Main content can be reached with a skip link
    ${skip_target}=  Get Attribute  css=a.skip-link  href
    Should Be Equal As Strings  ${skip_target}  \#main-content
    ${tabindex}=  Get Attribute  id=main-content  tabindex
    Should Be Equal As Strings  ${tabindex}  -1

Reference table and row actions have accessible names
    Add Reference  book  issue131-a11y  Eeva Esimerkki  Testiviite  2020
    ...  publisher=Testikustantaja
    Get Element Count  role=table[name="Viiteluettelo"]  ==  1
    Get Element Count  role=columnheader[name="Toiminnot"]  ==  1

    ${row}=  Set Variable  css=tbody tr:has(td:text-is("issue131-a11y"))
    Get Element Count  ${row} >> role=link[name="Lataa lähteen issue131-a11y BibTeX"]  ==  1
    Get Element Count  ${row} >> role=link[name="Muokkaa viitettä issue131-a11y"]  ==  1
    Get Element Count  ${row} >> role=button[name="Poista lähde issue131-a11y"]  ==  1
    Get Element Count  ${row} >> role=textbox[name="Lisää tägi lähteelle issue131-a11y"]  ==  1
    Get Element Count  ${row} >> role=button[name="Lisää tägi lähteelle issue131-a11y"]  ==  1

*** Keywords ***
Remove Accessibility Test Reference
    Homepage
    ${count}=  Get Element Count  css=tbody tr:has(td:text-is("issue131-a11y"))
    IF  ${count} > 0
        Handle Future Dialogs  action=accept
        Click  css=tbody tr:has(td:text-is("issue131-a11y")) >> button[aria-label="Poista lähde issue131-a11y"]
    END
