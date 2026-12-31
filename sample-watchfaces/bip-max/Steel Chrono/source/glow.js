// <night-glow>
// At night (sunset to sunrise, from the watch's own weather data; 18:00 to 06:00 when it has none) every wake-up lights the display blue for 5 seconds.
{
  const GLOW_MS = 5000
  const glowClock = new GlowTime()
  let glowTimer = null
  const glowSwap = (widget, spot, file) => {
    widget.setProperty(ui.prop.MORE, { x: pxv(spot.x), y: pxv(spot.y), w: pxv(spot.w), h: pxv(spot.h), src: A(file) })
  }
  // the lit display behind the characters, and the light around them
  const glowPicture = (lit) => {
    glowSwap(W.nightglow, LAYOUT.nightglow, lit ? 'lcd/glow.png' : 'lcd/blank.png')
    glowSwap(W.crystal, LAYOUT.crystal, lit ? 'lcd/veil.png' : 'lcd/clear.png')
  }
  const glowIsNight = () => {
    let rise = 6 * 60, set = 18 * 60
    try {
      const forecast = new glowSensors.Weather().getForecast()
      const today = forecast.tideData.data[0]
      if (today.sunrise && today.sunset) { rise = today.sunrise.hour * 60 + today.sunrise.minute; set = today.sunset.hour * 60 + today.sunset.minute }
    } catch (e) {}
    const now = glowClock.getHours() * 60 + glowClock.getMinutes()
    return now < rise || now >= set
  }
  const glowOff = () => {
    if (glowTimer) { clearTimeout(glowTimer); glowTimer = null }
    glowPicture(false)
  }
  const glowWake = () => {
    glowOff()
    if (!glowIsNight()) return
    glowPicture(true)
    glowTimer = setTimeout(glowOff, GLOW_MS)
  }
  ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: glowWake, pause_call: glowOff })
  glowWake()
}
// </night-glow>
