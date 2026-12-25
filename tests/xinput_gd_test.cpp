// Inject XInput slots after WGI discovery, without contacting a controller.
#include "../src/drivers/xinput.cpp"
#include <cassert>
#include <cstdio>

static WORD product = 0x201B;
static BYTE battery = BATTERY_TYPE_ALKALINE, level = BATTERY_LEVEL_MEDIUM;
static bool connected = true;
static DWORD WINAPI State(DWORD user, XINPUT_STATE*) {
    return !user && connected ? ERROR_SUCCESS : ERROR_DEVICE_NOT_CONNECTED;
}
static DWORD WINAPI Caps(DWORD, DWORD, DWORD, XInputCapsEx* c) {
    c->vid = 0x2DC8; c->pid = product; return ERROR_SUCCESS;
}
static DWORD WINAPI Battery(DWORD, BYTE type, XINPUT_BATTERY_INFORMATION* b) {
    if (type != BATTERY_DEVTYPE_GAMEPAD) return ERROR_DEVICE_NOT_CONNECTED;
    b->BatteryType = battery; b->BatteryLevel = level; return ERROR_SUCCESS;
}
int main() {
    XInputApi api{Battery, State, Caps};
    PollContext ctx;
    DeviceStatus measured;
    measured.percent = 42;
    measured.key = L"8bitdo:201B:slot:0";
    ctx.Add(measured, 0x2DC8, product);
    PollSlots(ctx, api, false, 1, 1);
    assert(ctx.out.size() == 1 && ctx.out[0].percent == 42);
    auto poll = [&] { ctx = {}; PollSlots(ctx, api, false, 0, 0); };
    poll();
    assert(ctx.out.size() == 1 && ctx.out[0].key == measured.key && ctx.out[0].percent == -1 && ctx.out[0].levelText == L"Medium");
    connected = false; poll(); assert(ctx.out.empty());
    connected = true; level = 255; poll();
    assert(ctx.out.size() == 1 && ctx.out[0].levelText.empty() && ctx.out[0].percent < 0);
    battery = BATTERY_TYPE_WIRED; poll();
    assert(ctx.out.size() == 1 && !ctx.out[0].unsupported && ctx.out[0].percent < 0);
    product = 0x310A; poll();
    assert(ctx.out.size() == 1 && ctx.out[0].unsupported);
    battery = BATTERY_TYPE_ALKALINE; level = BATTERY_LEVEL_LOW; poll();
    assert(ctx.out.size() == 1 && !ctx.out[0].unsupported && ctx.out[0].levelText == L"Low");
    puts("XInput GD fallback, dedup, reconnect and 2C OK");
}
