*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Homepage

*** Test Cases ***
Add and remove tag from a book
    Add And Remove Tag  book  ui-tag-book  publisher=Kustantaja
    ...  tags=tutkimus, seminaari

Add and remove tag from an article
    Add And Remove Tag  article  ui-tag-article  journal=Julkaisu
    ...  tags=tutkimus, seminaari

Add and remove tag from a conference article
    Add And Remove Tag  conference_article  ui-tag-conference
    ...  booktitle=Konferenssi  tags=tutkimus, seminaari

Reject more than ten tags on one reference
    Click  text="Lisää viite"
    Select Options By  id=reference_type  value  book
    Fill Reference Fields  too-many-tags  Eeva Esimerkki  Testinimi  2020
    ...  publisher=Kustantaja
    Fill Text  id=tags
    ...  tag-1,tag-2,tag-3,tag-4,tag-5,tag-6,tag-7,tag-8,tag-9,tag-10,tag-11
    Click  button[type="submit"]
    Get Text  role=alert  ==  Lähteelle voi lisätä enintään 10 tägiä.
    Go To  http://localhost:5001
    Get Element Count  css=tbody tr:has(td:text-is("too-many-tags"))  ==  0

*** Keywords ***
Add And Remove Tag
    [Arguments]  ${type}  ${cite_key}  &{details}
    Add Reference  ${type}  ${cite_key}  Eeva Esimerkki  Testinimi  2020
    ...  &{details}
    ${row}=  Set Variable  css=tbody tr:has(td:text-is("${cite_key}"))
    Get Text  role=status  ==  Viite lisättiin onnistuneesti.
    Get Text  ${row}  contains  tutkimus
    Get Text  ${row}  contains  seminaari

    Fill Text  ${row} input[name="name"]  lisatty-jalkikateen
    Click  ${row} >> text="Lisää tägi"
    Get Text  role=status  ==  Tägi lisättiin lähteelle.
    Get Text  ${row}  contains  lisatty-jalkikateen

    Click  ${row} >> button[aria-label="Poista tägi tutkimus lähteeltä ${cite_key}"]
    Get Text  role=status  ==  Tägi poistettiin lähteeltä.
    Get Text  ${row}  not contains  tutkimus
    Handle Future Dialogs  action=accept
    Click  ${row} >> text="Poista"
    Get Element Count  ${row}  ==  0
