// <night-glow>
// At night (sunset to sunrise, from the watch's own weather data; 18:00 to 06:00 when it has none) every wake-up lights the luminous parts (markers, 12, hands) for 5 seconds; nothing else on the dial changes.
{
  const GLOW_MS = 5000
  const glowClock = new GlowTime()
  let glowTimer = null
  // the glowing hands lie under the ordinary ones, in the same place: hiding the ordinary ones shows them
  const glowPicture = (lit) => {
    const s = LAYOUT.nightlume
    W.nightlume.setProperty(ui.prop.MORE, { x: pxv(s.x), y: pxv(s.y), w: pxv(s.w), h: pxv(s.h), src: A(lit ? 'sky/lume.png' : 'sky/blank.png') })
    W.dayhands.setProperty(ui.prop.VISIBLE, !lit)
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
  // the little AM / PM needle: looked at when the watch wakes and once a minute
  const ampmTurn = () => {
    const s = LAYOUT.ampm
    W.ampm.setProperty(ui.prop.MORE, { x: pxv(s.x), y: pxv(s.y), w: pxv(s.w), h: pxv(s.h), src: A(glowClock.getHours() < 12 ? 'sky/am.png' : 'sky/pm.png') })
  }
  const glowOff = () => {
    if (glowTimer) { clearTimeout(glowTimer); glowTimer = null }
    glowPicture(false)
  }
  const glowWake = () => {
    ampmTurn()
    glowOff()
    if (!glowIsNight()) return
    glowPicture(true)
    glowTimer = setTimeout(glowOff, GLOW_MS)
  }
  ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: glowWake, pause_call: glowOff })
  glowClock.onPerMinute(ampmTurn)
  glowWake()
}
// </night-glow>
