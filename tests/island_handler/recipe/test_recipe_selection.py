"""Recipe selection gives up instead of scrolling forever.

The fake page list resolves the recipe by index, so the loop must stop on its
own: the bottom confirmation needs two identical pages in a row, which is what
keeps a stale swipe from turning the list forever.
"""
import pytest

import module.island_handler.recipe as recipe_module
from module.base.button import Button
from module.island_handler.recipe import IslandRecipe


@pytest.fixture(autouse=True)
def fake_button_actions(monkeypatch):
    # Button.match reads a real screenshot; the fake page has none, so every
    # relocated product card is treated as visible.
    monkeypatch.setattr(recipe_module.Button, 'load_color', lambda self, image: None)
    monkeypatch.setattr(recipe_module.Button, 'match', lambda self, image, **kwargs: True)


class FakeDevice:
    def __init__(self):
        self.clicks = []
        self.cleared = 0
        self.image = None

    def click(self, button, *args, **kwargs):
        self.clicks.append(button.name)

    def click_record_clear(self):
        self.cleared += 1

    def screenshot(self):
        return None


class FakeGrid:
    """A recipe page; `at_bottom` mirrors the grid origin the real scan reports."""

    def __init__(self, count, at_bottom=False):
        self.buttons = [
            Button(area=(0, index * 134, 280, (index + 1) * 134), color=(),
                   button=(0, index * 134, 280, (index + 1) * 134), name='recipe-%d' % index)
            for index in range(count)
        ]
        self.origin = (181, 71) if at_bottom else (181, 114)
        self.grid_shape = (1, 4) if at_bottom else (1, count)


class FakeRecipe(IslandRecipe):
    """Visible recipe ids per page, scrolling only when `pages` has more."""

    def __init__(self, pages, scanned=None, max_iterations=30):
        self.pages = pages
        self.page = 0
        self.scanned = scanned if scanned is not None else [i for page in pages for i in page]
        self.all_recipe_stocks = {recipe_id: 0 for recipe_id in self.scanned}
        self.device = FakeDevice()
        self.selected = None
        self.page_turns = 0
        self.max_iterations = max_iterations
        self.at_bottom = False

    @property
    def recipe_ids(self):
        return list(self.pages[self.page])

    @property
    def recipe_grid(self):
        return FakeGrid(len(self.pages[self.page]), at_bottom=self.at_bottom)

    def _recipe_list_is_short(self, grid):
        # Short-list detection reads the next card's title from the screenshot.
        return False

    def loop(self, timeout=None, **kwargs):
        for index in range(self.max_iterations):
            yield index

    def get_active_recipe_id(self):
        return self.selected

    def next_recipe_page(self):
        self.page_turns += 1
        if self.page + 1 < len(self.pages):
            self.page += 1
            self.at_bottom = False
        else:
            self.at_bottom = True

    def prev_recipe_page(self):
        self.page_turns += 1
        if self.page > 0:
            self.page -= 1
            self.at_bottom = False

    def click_recipe(self, button):
        self.selected = self.pages[self.page][int(button.split('-')[1])]


def make_recipe(pages, scanned=None):
    recipe = FakeRecipe(pages, scanned=scanned)

    def click(button, *args, **kwargs):
        recipe.device.clicks.append(button.name)
        recipe.click_recipe(button.name)

    recipe.device.click = click
    return recipe


def test_recipe_on_the_first_page_is_selected():
    recipe = make_recipe([[101001, 101002, 101003]])

    assert recipe.set_recipe(101002) is True
    assert recipe.device.clicks == ['recipe-1']
    assert recipe.page_turns == 0


def test_recipe_on_a_later_page_is_selected_after_scrolling():
    recipe = make_recipe([[101001, 101002], [101003, 101007]])

    assert recipe.set_recipe(101007) is True
    assert recipe.device.clicks == ['recipe-1']
    assert recipe.page_turns == 1


def test_unreachable_recipe_stops_instead_of_scrolling_forever():
    # 101007 was in the scan but the page never reaches it: the list swallows
    # the swipe, which is what the log showed before GameTooManyClickError.
    recipe = make_recipe([[101001, 101002, 101003]], scanned=[101001, 101002, 101003, 101007])

    assert recipe.set_recipe(101007) is False
    # The bottom is confirmed by two identical pages, so it stops after a few
    # turns instead of scrolling until the click limit like the log showed.
    assert 0 < recipe.page_turns <= 8
    assert recipe.device.cleared >= 1
