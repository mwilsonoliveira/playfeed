import { describe, expect, it } from "vitest";
import type { Giveaway } from "@playfeed/contracts";
import { filterGiveaways, giveawayStores } from "../lib/giveaways";

const items: Giveaway[] = [
  {id:1, title:"RPG clássico", platforms:["Steam","PC"], published_at:"2026-12-26", ends_at:null, url:"https://www.gamerpower.com/test-1"},
  {id:2, title:"Adventure", platforms:["GOG"], published_at:"2026-12-26", ends_at:null, url:"https://www.gamerpower.com/test-2"},
];

describe("NAV-06 offer directory", () => {
  it("combines the store filter with a case-insensitive trimmed title/platform search", () => {
    expect(filterGiveaways(items,"Steam","  RPG ")).toEqual([items[0]]);
    expect(filterGiveaways(items,"GOG","rpg")).toEqual([]);
    expect(filterGiveaways(items,"all","steam")).toEqual([items[0]]);
    expect(filterGiveaways(items,"all","")).toEqual(items);
  });
  it("keeps the active store selectable when its offers disappear", () => {
    expect(giveawayStores([], "Itch.io")).toEqual(["Steam","Epic Games","GOG","Itch.io"]);
    expect(giveawayStores(items,"all")).toEqual(["Steam","Epic Games","GOG","PC"]);
  });
});
