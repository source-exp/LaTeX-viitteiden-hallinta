*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser

*** Test Cases ***
DOI Lookup Fills Article Form Fields
    Homepage
    Click  text="Lisää viite"
    Select Options By  id=reference_type  value  article
    Select Options By  id=identifier_type  value  doi
    Fill Text  id=identifier  10.1234/example
    Evaluate JavaScript  ${None}
    ...  () => {
    ...      window.fetch = async () => new Response(
    ...          JSON.stringify({
    ...              title: "Test article",
    ...              author: "Test author",
    ...              year: "2024",
    ...              journal: "Test journal",
    ...          }),
    ...          {status: 200, headers: {"Content-Type": "application/json"}},
    ...      );
    ...  }

    Click  id=lookup-button
    Wait Until Keyword Succeeds  5s  100ms
    ...  Get Text  id=lookup-status  ==  Viitteen tiedot haettiin.
    Get Property  id=title  value  ==  Test article
    Get Property  id=author  value  ==  Test author
    Get Property  id=year  value  ==  2024
    Get Property  id=journal  value  ==  Test journal

ACM Link Lookup Fills Article Form Fields
    Homepage
    Click  text="Lisää viite"
    Select Options By  id=reference_type  value  article
    Select Options By  id=identifier_type  value  url
    Fill Text  id=identifier  https://dl.acm.org/doi/10.1145/example
    ${body}=  Set Variable
    ...  {"title":"Test article","author":"Test author","year":"2024","journal":"Test journal"}
    Mock Lookup Response  200  ${body}

    Click  id=lookup-button
    Wait Until Keyword Succeeds  5s  100ms
    ...  Get Text  id=lookup-status  ==  Viitteen tiedot haettiin.
    Get Property  id=title  value  ==  Test article
    Get Property  id=author  value  ==  Test author
    Get Property  id=year  value  ==  2024
    Get Property  id=journal  value  ==  Test journal

ISBN Lookup Fills Book Form Fields
    Homepage
    Click  text="Lisää viite"
    Select Options By  id=reference_type  value  book
    Select Options By  id=identifier_type  value  isbn
    Fill Text  id=identifier  9789510000000
    ${body}=  Set Variable
    ...  {"title":"Test book","author":"Test author","year":"2023","publisher":"Test publisher"}
    Mock Lookup Response  200  ${body}

    Click  id=lookup-button
    Wait Until Keyword Succeeds  5s  100ms
    ...  Get Text  id=lookup-status  ==  Viitteen tiedot haettiin.
    Get Property  id=title  value  ==  Test book
    Get Property  id=author  value  ==  Test author
    Get Property  id=year  value  ==  2023
    Get Property  id=publisher  value  ==  Test publisher

Lookup Errors Are Shown Without Filling The Form
    Homepage
    Click  text="Lisää viite"
    Select Options By  id=identifier_type  value  doi
    Fill Text  id=identifier  10.1234/unknown

    FOR  ${status}  ${message}  IN
    ...  400  Virheellinen DOI-tunniste.
    ...  404  Tunnisteella ei löytynyt viitteen tietoja.
    ...  502  Viitetietojen haku epäonnistui.
        ${body}=  Evaluate  json.dumps({"error": $message})  modules=json
        Mock Lookup Response  ${status}  ${body}
        Click  id=lookup-button
        Wait Until Keyword Succeeds  5s  100ms
        ...  Get Text  id=lookup-status  ==  ${message}
        ${title}=  Get Property  id=title  value
        Should Be Empty  ${title}
    END

*** Keywords ***
Mock Lookup Response
    [Arguments]  ${status}  ${body}
    &{response}=  Create Dictionary  status=${status}  body=${body}
    Evaluate JavaScript  ${None}
    ...  (response) => {
    ...      window.fetch = async () => new Response(
    ...          response.body,
    ...          {
    ...              status: response.status,
    ...              headers: {"Content-Type": "application/json"},
    ...          },
    ...      );
    ...  }
    ...  arg=${response}
