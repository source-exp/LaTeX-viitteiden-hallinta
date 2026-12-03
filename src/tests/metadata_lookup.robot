*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser

*** Test Cases ***
Lookup Fills Article Form Fields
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

    ${result}=  Evaluate JavaScript  ${None}
    ...  async () => {
    ...      document.getElementById("lookup-button").click();
    ...      await new Promise((resolve) => setTimeout(resolve, 0));
    ...      return {
    ...          status: document.getElementById("lookup-status").textContent,
    ...          title: document.getElementById("title").value,
    ...          author: document.getElementById("author").value,
    ...          year: document.getElementById("year").value,
    ...          journal: document.getElementById("journal").value,
    ...      };
    ...  }
    Should Be Equal As Strings  ${result}[status]  Viitteen tiedot haettiin.
    Should Be Equal As Strings  ${result}[title]  Test article
    Should Be Equal As Strings  ${result}[author]  Test author
    Should Be Equal As Strings  ${result}[year]  2024
    Should Be Equal As Strings  ${result}[journal]  Test journal
