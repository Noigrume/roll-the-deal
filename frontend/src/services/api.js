import axios from "axios";

const client = axios.create({
  baseURL: "/api",
});

// Maps frontend sort values to backend sort_by + sort_order params
const SORT_MAP = {
  price_asc: { sort_by: "deal_price", sort_order: "asc" },
  price_desc: { sort_by: "deal_price", sort_order: "desc" },
  discount_desc: { sort_by: "discount_percent", sort_order: "desc" },
  newest: { sort_by: "created_at", sort_order: "desc" },
};

export async function getDeals(filters = {}) {
  const params = {};
  for (const [key, value] of Object.entries(filters)) {
    if (value !== "" && value !== null && value !== undefined) {
      if (key === "sort") {
        const mapped = SORT_MAP[value];
        if (mapped) {
          params.sort_by = mapped.sort_by;
          params.sort_order = mapped.sort_order;
        }
      } else if (key === "availability") {
        // Map availability string to boolean available param
        if (value === "true") params.available = true;
        else if (value === "false") params.available = false;
      } else if (key === "price_min") {
        params.min_price = value;
      } else if (key === "price_max") {
        params.max_price = value;
      } else {
        params[key] = value;
      }
    }
  }
  const { data } = await client.get("/deals", { params });
  return data;
}

export async function getDealFilters() {
  const { data } = await client.get("/deals/filters");
  return data;
}

export async function createAlert(alertData) {
  const { data } = await client.post("/alerts", alertData);
  return data;
}

export async function getAlerts(email) {
  const { data } = await client.get("/alerts", { params: { email } });
  return data;
}

export async function deleteAlert(id) {
  const { data } = await client.delete(`/alerts/${id}`);
  return data;
}
