*** Settings ***
Documentation    System tests for the simulated liquid handler. All volumes are in microlitres.
Resource         liquid_handling.resource
Test Setup       Initialize
Test Teardown    Reset

*** Test Cases ***
Dispense In Two Parts And Eject The Empty Tip
    [Tags]    smoke
    Load Tip    100
    Dispense    40
    Tip Should Contain    60
    Dispense    60
    Tip Should Contain    0
    Eject Tip
    ${status}=    Get System Status
    Should Be Equal    ${status}[has_tip]    ${False}

A Full Tip Rejects One More Microlitre
    [Tags]    boundary
    Load Tip    ${CAPACITY_UL}
    Run Keyword And Expect Error    ValueError: Aspiration would exceed pipette capacity.
    ...    Aspirate    1
    Tip Should Contain    ${CAPACITY_UL}
    Dispense    ${CAPACITY_UL}
    Tip Should Contain    0

Zero Volume Is Rejected Without Losing Liquid
    [Tags]    invalid-input
    Load Tip    50
    Run Keyword And Expect Error    ValueError: Volume must be greater than zero.
    ...    Dispense    0
    Tip Should Contain    50

Emergency Stop Blocks Dispensing Until Reset
    [Tags]    emergency-stop    recovery
    Load Tip    50
    Emergency Stop
    System State Should Be    stopped
    Run Keyword And Expect Error    Emergency stop active. Reset required.
    ...    Dispense    10
    Tip Should Contain    50
    Reset And Verify Recovery

Hardware Failure Blocks Aspiration Until Reset
    [Tags]    hardware-error    recovery
    Load Tip    50
    Simulate Hardware Error
    System State Should Be    faulted
    Run Keyword And Expect Error    Simulated hardware error. Reset required.
    ...    Aspirate    10
    Tip Should Contain    50
    Reset And Verify Recovery
