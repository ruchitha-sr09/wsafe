document.addEventListener('DOMContentLoaded', () => {
  const sosButton = document.getElementById('sosButton');
  const sosStatus = document.getElementById('sosStatus');
  const sosForm = document.getElementById('sosForm');
  const latInput = document.getElementById('latInput');
  const lngInput = document.getElementById('lngInput');
  const serviceList = document.getElementById('serviceList');

  if (sosButton && sosStatus && sosForm) {
    sosButton.addEventListener('click', () => {
      sosStatus.textContent = 'Capturing location...';
      if (!navigator.geolocation) {
        sosStatus.textContent = 'Geolocation is not supported.';
        sosForm.style.display = 'flex';
        return;
      }

      navigator.geolocation.getCurrentPosition(
        (position) => {
          const lat = position.coords.latitude;
          const lng = position.coords.longitude;
          latInput.value = lat;
          lngInput.value = lng;
          sosStatus.textContent = 'Location ready';
          sosForm.style.display = 'flex';
          loadServices(lat, lng);
        },
        () => {
          sosStatus.textContent = 'Unable to access GPS right now.';
          sosForm.style.display = 'flex';
        }
      );
    });

    sosForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      const formData = new FormData(sosForm);
      const response = await fetch('/api/sos', {
        method: 'POST',
        body: formData,
      });
      const payload = await response.json();
      sosStatus.textContent = payload.message || 'Emergency alert recorded.';
      sosForm.reset();
      sosForm.style.display = 'none';
    });
  }

  if (serviceList) {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => loadServices(position.coords.latitude, position.coords.longitude),
        () => loadServices('', '')
      );
    } else {
      loadServices('', '');
    }
  }

  async function loadServices(lat, lng) {
    const response = await fetch(`/api/services?lat=${lat || ''}&lng=${lng || ''}`);
    const services = await response.json();
    serviceList.innerHTML = services.map((service) => `
      <div class="list-card">
        <strong>${service.name}</strong>
        <div>${service.type}</div>
        <small>${service.address}</small>
      </div>
    `).join('');
  }
});
