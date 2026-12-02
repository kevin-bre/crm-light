<script setup>
import { computed, nextTick, ref, useId } from 'vue'

// A searchable customer selection. Typing filters by customer name and by the
// titles of the customer's opportunities. Usable with mouse and keyboard.
const props = defineProps({
  // [{ id, name, opportunityTitles: ['Kassensystem', ...] }], sorted by name.
  customers: { type: Array, required: true },
})
// Selected customer id; '' stands for "all customers".
const selectedId = defineModel({ type: [Number, String], default: '' })

const query = ref('')
const open = ref(false)
// Index of the option highlighted by the arrow keys or the mouse.
const activeIndex = ref(0)
// Unique id prefix, needed to link the input to its list for screen readers.
const listId = useId()

const ALL_CUSTOMERS = { id: '', name: 'Alle Kunden', matchedTitle: '' }

const selectedName = computed(
  () => props.customers.find((customer) => customer.id === selectedId.value)?.name ?? ALL_CUSTOMERS.name,
)

// "All customers" always comes first, then every customer whose name matches.
// A customer that matches only through an opportunity shows that title as a hint.
const options = computed(() => {
  const search = query.value.trim().toLowerCase()
  const matches = []
  for (const customer of props.customers) {
    if (customer.name.toLowerCase().includes(search)) {
      matches.push({ id: customer.id, name: customer.name, matchedTitle: '' })
      continue
    }
    const matchedTitle = customer.opportunityTitles.find((title) => title.toLowerCase().includes(search))
    if (matchedTitle) matches.push({ id: customer.id, name: customer.name, matchedTitle })
  }
  return [ALL_CUSTOMERS, ...matches]
})

function optionId(index) {
  return `${listId}-${index}`
}

function openList() {
  open.value = true
  activeIndex.value = 0
}

function closeList() {
  open.value = false
  query.value = ''
}

function choose(option) {
  selectedId.value = option.id
  closeList()
}

// Moves the highlight with the arrow keys and wraps around at both ends.
async function moveHighlight(step) {
  if (!open.value) return openList()
  const count = options.value.length
  activeIndex.value = (activeIndex.value + step + count) % count
  // Wait until Vue has updated the list, then keep the highlighted entry visible.
  await nextTick()
  document.getElementById(optionId(activeIndex.value))?.scrollIntoView({ block: 'nearest' })
}

function chooseHighlighted() {
  if (open.value) choose(options.value[activeIndex.value])
}
</script>

<template>
  <div class="picker">
    <input
      v-model="query"
      type="text"
      role="combobox"
      aria-label="Pipeline nach Kunde filtern"
      aria-autocomplete="list"
      :aria-expanded="open"
      :aria-controls="listId"
      :aria-activedescendant="open ? optionId(activeIndex) : undefined"
      :placeholder="selectedName"
      :class="{ 'has-selection': selectedId !== '' }"
      autocomplete="off"
      @focus="openList"
      @click="open = true"
      @input="openList"
      @keydown.down.prevent="moveHighlight(1)"
      @keydown.up.prevent="moveHighlight(-1)"
      @keydown.enter.prevent="chooseHighlighted"
      @keydown.esc="closeList"
      @blur="closeList"
    />
    <ul v-if="open" :id="listId" role="listbox" class="picker-list">
      <!-- mousedown.prevent keeps the focus in the input, so blur does not close the list before the click counts. -->
      <li
        v-for="(option, index) in options"
        :id="optionId(index)"
        :key="option.id"
        role="option"
        :aria-selected="option.id === selectedId"
        :class="{ active: index === activeIndex, selected: option.id === selectedId }"
        @mousedown.prevent="choose(option)"
        @mouseenter="activeIndex = index"
      >
        <span>{{ option.name }}</span>
        <small v-if="option.matchedTitle">Opportunity: {{ option.matchedTitle }}</small>
      </li>
      <li v-if="options.length === 1" class="picker-empty" role="presentation">Kein Kunde gefunden</li>
    </ul>
  </div>
</template>
