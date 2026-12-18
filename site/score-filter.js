(() => {
  const input = document.getElementById('rr-search');
  const status = document.getElementById('rr-count');
  const boards = [...document.querySelectorAll('#rr-fixtures .rr-scoregrid')];
  const normalize = value => value.toLowerCase().replace(/thunderbirds/g,'thunderbird').replace(/[^a-z0-9]/g,'');
  const cards = boards.flatMap(board => [...board.children].map(card => ({
    card, text: normalize(card.dataset.clubs + ' ' + [...card.querySelectorAll('.rr-row span')].map(row=>row.textContent).join(' '))
  })));
  function filter() {
    const term = normalize(input.value);
    let visible = 0;
    for (const {card,text} of cards) {
      card.hidden = !text.includes(term);
      if (!card.hidden) visible++;
    }
    for (const board of boards) {
      board.hidden = board.previousElementSibling.hidden = !board.querySelector('a:not([hidden])');
    }
    status.textContent = visible ? visible + ' of ' + cards.length + ' games · Home team listed first' : 'No matches. Try a shorter team name.';
  }
  input.addEventListener('input',filter);
  input.parentElement.hidden = false;
  filter();
})();
