*** Settings ***
Documentation    Check handoffs between the plate station, gripper and liquid handler.
Resource         resources/liquid_handling.resource
Test Setup       Initialize
Test Teardown    Reset
Test Tags        workcell

*** Test Cases ***
Load Fill And Return A Plate
    [Tags]    workcell-demo    smoke
    Plate Should Be At    plate station
    Pick Up Plate
    Plate Should Be At    gripper
    Place Plate    deck
    Plate Should Be At    deck
    Arm Should Be At    home
    Load Tip    80
    Dispense    40    A
    Dispense    40    B
    Eject Tip
    Tip Should Be Detached
    Pick Up Plate
    Place Plate    plate station
    Plate Should Be At    plate station
    Well Should Contain    A    40
    Well Should Contain    B    40
    Well Should Contain    C    0
    Well Should Contain    D    0

Missing Plate Can Be Loaded Without Losing The Tip Contents
    [Tags]    recovery
    Load Tip    30
    Run Keyword And Expect Error    Load the plate onto the deck before dispensing.
    ...    Dispense    30    D
    Tip Should Contain    30
    Pick Up Plate
    Place Plate    deck
    Dispense    30    D
    Well Should Contain    D    30
    Tip Should Contain    0

Emergency Stop Prevents A Pending Placement
    [Tags]    emergency-stop
    Pick Up Plate
    Emergency Stop
    Run Keyword And Expect Error    Emergency stop active. Reset required.
    ...    Place Plate    deck
    Plate Should Be At    gripper
    Reset
    Plate Should Be At    plate station
    Arm Should Be At    home
